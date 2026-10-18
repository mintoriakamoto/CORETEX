// The capstone: working set is FIXED at 256 KiB and cannot be shrunk (the function needs it).
// Apply every lever that does NOT change the computed function. What is actually available?
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <cuda_runtime.h>
const int TBL = 131072;         // 256 KiB - irreducible
const int N   = 1<<22;

__global__ void base(const uint16_t* __restrict__ t, const uint32_t* __restrict__ in,
                     uint8_t* __restrict__ o, int n){
  int i=blockIdx.x*blockDim.x+threadIdx.x; if(i>=n) return;
  o[i]=(uint8_t)((t[in[i]]>>8)&3); }
__global__ void ldg(const uint16_t* __restrict__ t, const uint32_t* __restrict__ in,
                    uint8_t* __restrict__ o, int n){
  int i=blockIdx.x*blockDim.x+threadIdx.x; if(i>=n) return;
  o[i]=(uint8_t)((__ldg(&t[in[i]])>>8)&3); }
__global__ void pack(const uint16_t* __restrict__ t, const uint32_t* __restrict__ in,
                     uint8_t* __restrict__ o, int n){
  int q=blockIdx.x*blockDim.x+threadIdx.x; int i=q*4; if(i>=n) return; uint8_t b=0;
  #pragma unroll
  for(int k=0;k<4;k++){int j=i+k; if(j<n) b|=(uint8_t)(((t[in[j]]>>8)&3)<<(k*2));}
  o[q]=b; }
__global__ void packpersist(const uint16_t* __restrict__ t, const uint32_t* __restrict__ in,
                            uint8_t* __restrict__ o, int n){
  int stride=gridDim.x*blockDim.x;
  for(int q=blockIdx.x*blockDim.x+threadIdx.x; q*4<n; q+=stride){
    int i=q*4; uint8_t b=0;
    #pragma unroll
    for(int k=0;k<4;k++){int j=i+k; if(j<n) b|=(uint8_t)(((__ldg(&t[in[j]])>>8)&3)<<(k*2));}
    o[q]=b; } }
int main(){
  uint16_t* ht=(uint16_t*)malloc((size_t)TBL*2); for(int i=0;i<TBL;i++) ht[i]=(uint16_t)(i*37);
  uint32_t* hin=(uint32_t*)malloc((size_t)N*4);
  srand(5); for(int i=0;i<N;i++) hin[i]=(uint32_t)(rand()%TBL);
  uint16_t* dt; uint32_t* di; uint8_t* do_;
  cudaMalloc(&dt,(size_t)TBL*2); cudaMalloc(&di,(size_t)N*4); cudaMalloc(&do_,N);
  cudaMemcpy(dt,ht,(size_t)TBL*2,cudaMemcpyHostToDevice);
  cudaMemcpy(di,hin,(size_t)N*4,cudaMemcpyHostToDevice);
  int blk=256, gF=(N+blk-1)/blk, gQ=(N/4+blk-1)/blk, gP=320, reps=5;
  // WARM ALL
  for(int w=0;w<3;w++){ base<<<gF,blk>>>(dt,di,do_,N); ldg<<<gF,blk>>>(dt,di,do_,N);
    pack<<<gQ,blk>>>(dt,di,do_,N); packpersist<<<gP,blk>>>(dt,di,do_,N); }
  cudaDeviceSynchronize();
  // L2 persistence tuned for 256 KiB in 24 MiB -> it should already fit; set anyway
  cudaDeviceSetLimit(cudaLimitPersistingL2CacheSize, 24u<<20);
  cudaStreamAttrValue av={};
  av.accessPolicyWindow.base_ptr=(void*)dt; av.accessPolicyWindow.num_bytes=(size_t)TBL*2;
  av.accessPolicyWindow.hitRatio=1.0f;
  av.accessPolicyWindow.hitProp=cudaAccessPropertyPersisting;
  av.accessPolicyWindow.missProp=cudaAccessPropertyStreaming;
  cudaStreamSetAttribute(0,cudaStreamAttributeAccessPolicyWindow,&av);
  for(int w=0;w<3;w++) packpersist<<<gP,blk>>>(dt,di,do_,N);
  cudaDeviceSynchronize();
  double r[4]; const char* nm[4]={"base            (u8 out, full grid)",
    "  + __ldg       ","  + packed out  ","  + persistent  "};
  for(int v=0;v<4;v++){
    cudaEvent_t A,B; cudaEventCreate(&A);cudaEventCreate(&B);
    cudaEventRecord(A);
    for(int i=0;i<reps;i++){
      if(v==0) base<<<gF,blk>>>(dt,di,do_,N);
      else if(v==1) ldg<<<gF,blk>>>(dt,di,do_,N);
      else if(v==2) pack<<<gQ,blk>>>(dt,di,do_,N);
      else packpersist<<<gP,blk>>>(dt,di,do_,N); }
    cudaEventRecord(B); cudaEventSynchronize(B); float ms; cudaEventElapsedTime(&ms,A,B);
    r[v]=(double)N*reps/(ms/1000.0)/1e9;
    printf("%s : %8.2f Gdec/s (%5.2fx)\n",nm[v],r[v],r[v]/r[0]);
  }
  printf("\nworking set 256 KiB, irreducible. best available: %.2fx\n", r[3]/r[0] > r[1]/r[0] ? r[3]/r[0] : r[1]/r[0]);
  return 0;
}
