// Two unexplored hardware levers:
//  A) __constant__ memory for a 64 KiB LUT (the size matches exactly)
//  B) cudaAccessPolicyWindow -- pin a >L2 working set in L2 by hardware policy
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <cuda_runtime.h>
const int TBL = 65536;            // 64 KiB exactly
const int N   = 1<<22;

__constant__ uint8_t c_lut[TBL];
__global__ void k_const(const uint32_t* __restrict__ in, uint8_t* __restrict__ o, int n){
  int i=blockIdx.x*blockDim.x+threadIdx.x; if(i>=n) return;
  o[i] = c_lut[in[i]];
}
__global__ void k_global(const uint8_t* __restrict__ t, const uint32_t* __restrict__ in,
                         uint8_t* __restrict__ o, int n){
  int i=blockIdx.x*blockDim.x+threadIdx.x; if(i>=n) return;
  o[i] = __ldg(&t[in[i]]);
}
// B) big working set, optional L2 persistence
__global__ void k_big(const uint8_t* __restrict__ t, const uint32_t* __restrict__ in,
                      uint8_t* __restrict__ o, int n){
  int i=blockIdx.x*blockDim.x+threadIdx.x; if(i>=n) return;
  o[i] = __ldg(&t[in[i]]);
}
static float timeit(void(*launch)(), int reps){
  cudaEvent_t A,B; cudaEventCreate(&A); cudaEventCreate(&B);
  cudaEventRecord(A); for(int i=0;i<reps;i++) launch();
  cudaEventRecord(B); cudaEventSynchronize(B); float ms; cudaEventElapsedTime(&ms,A,B);
  return ms/reps;
}
int main(){
  uint8_t* hl=(uint8_t*)malloc(TBL); for(int i=0;i<TBL;i++) hl[i]=(uint8_t)(i*7);
  uint32_t* hin=(uint32_t*)malloc((size_t)N*4);
  srand(9); for(int i=0;i<N;i++) hin[i]=(uint32_t)(rand()%TBL);
  uint8_t *dl,*do_; uint32_t* di;
  cudaMalloc(&dl,TBL); cudaMalloc(&do_,N); cudaMalloc(&di,(size_t)N*4);
  cudaMemcpyToSymbol(c_lut,hl,TBL);
  cudaMemcpy(dl,hl,TBL,cudaMemcpyHostToDevice);
  cudaMemcpy(di,hin,(size_t)N*4,cudaMemcpyHostToDevice);
  int blk=256, grid=(N+blk-1)/blk, reps=5;
  // warm both
  for(int w=0;w<3;w++){ k_const<<<grid,blk>>>(di,do_,N); k_global<<<grid,blk>>>(dl,di,do_,N); }
  cudaDeviceSynchronize();
  double rg, rc;
  { cudaEvent_t A,B; cudaEventCreate(&A);cudaEventCreate(&B);
    cudaEventRecord(A); for(int i=0;i<reps;i++) k_global<<<grid,blk>>>(dl,di,do_,N);
    cudaEventRecord(B); cudaEventSynchronize(B); float ms; cudaEventElapsedTime(&ms,A,B);
    rg=(double)N*reps/(ms/1000.0)/1e9; }
  { cudaEvent_t A,B; cudaEventCreate(&A);cudaEventCreate(&B);
    cudaEventRecord(A); for(int i=0;i<reps;i++) k_const<<<grid,blk>>>(di,do_,N);
    cudaEventRecord(B); cudaEventSynchronize(B); float ms; cudaEventElapsedTime(&ms,A,B);
    rc=(double)N*reps/(ms/1000.0)/1e9; }
  printf("A) 64 KiB LUT\n");
  printf("   global (L1/__ldg) : %8.2f Ggather/s\n", rg);
  printf("   __constant__      : %8.2f Ggather/s  (%.3fx)\n", rc, rc/rg);

  // ---- B) L2 persistence on a 32 MB working set (over the 24 MiB L2) ----
  const size_t BIG = 32u<<20;
  uint8_t* hb=(uint8_t*)malloc(BIG); for(size_t i=0;i<BIG;i++) hb[i]=(uint8_t)(i*7);
  uint32_t* hidx=(uint32_t*)malloc((size_t)N*4);
  for(int i=0;i<N;i++) hidx[i]=(uint32_t)(rand()%(BIG));
  uint8_t* db; uint32_t* didx;
  cudaMalloc(&db,BIG); cudaMalloc(&didx,(size_t)N*4);
  cudaMemcpy(db,hb,BIG,cudaMemcpyHostToDevice);
  cudaMemcpy(didx,hidx,(size_t)N*4,cudaMemcpyHostToDevice);
  for(int w=0;w<3;w++) k_big<<<grid,blk>>>(db,didx,do_,N);
  cudaDeviceSynchronize();
  double r_no;
  { cudaEvent_t A,B; cudaEventCreate(&A);cudaEventCreate(&B);
    cudaEventRecord(A); for(int i=0;i<reps;i++) k_big<<<grid,blk>>>(db,didx,do_,N);
    cudaEventRecord(B); cudaEventSynchronize(B); float ms; cudaEventElapsedTime(&ms,A,B);
    r_no=(double)N*reps/(ms/1000.0)/1e9; }
  // sweep hitRatio: the documented rule is hitRatio <= window/size
  size_t persist = 24u<<20;
  cudaDeviceSetLimit(cudaLimitPersistingL2CacheSize, persist);
  double best=0; float besthr=0;
  printf("\nB) 32 MiB working set (L2 = 24 MiB) -- hitRatio sweep\n");
  printf("   %-10s %14s %8s\n","hitRatio","Ggather/s","vs none");
  printf("   %-10s %14.2f %8.3f\n","none",r_no,1.0);
  float hrs[4]={1.0f,0.75f,0.5f,0.25f};
  for(int h=0;h<4;h++){
    cudaStreamAttrValue av = {};
    av.accessPolicyWindow.base_ptr=(void*)db;
    av.accessPolicyWindow.num_bytes=BIG;
    av.accessPolicyWindow.hitRatio=hrs[h];
    av.accessPolicyWindow.hitProp=cudaAccessPropertyPersisting;
    av.accessPolicyWindow.missProp=cudaAccessPropertyStreaming;
    cudaStreamSetAttribute(0, cudaStreamAttributeAccessPolicyWindow, &av);
    for(int w=0;w<3;w++) k_big<<<grid,blk>>>(db,didx,do_,N);
    cudaDeviceSynchronize();
    cudaEvent_t A,B; cudaEventCreate(&A);cudaEventCreate(&B);
    cudaEventRecord(A); for(int i=0;i<reps;i++) k_big<<<grid,blk>>>(db,didx,do_,N);
    cudaEventRecord(B); cudaEventSynchronize(B); float ms; cudaEventElapsedTime(&ms,A,B);
    double r=(double)N*reps/(ms/1000.0)/1e9;
    printf("   %-10.2f %14.2f %8.3f\n",hrs[h],r,r/r_no);
    if(r>best){best=r;besthr=hrs[h];}
  }
  return 0;
}
