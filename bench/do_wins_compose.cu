// Do the optimisations compose? Four wins, applied singly and cumulatively. No atomics.
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <cuda_runtime.h>
const int N = 1<<22;
const int TBL_SMALL = 1024;    // 2 KiB
const int TBL_BIG   = 131072;  // 256 KiB
const int MASK = 3;            // 2-bit verdict

// V0: 1 thread/row, u8 out, 256 KiB table, full grid
__global__ void v0(const uint16_t* __restrict__ t, const uint32_t* __restrict__ in,
                   uint8_t* __restrict__ out, int n){
  int i=blockIdx.x*blockDim.x+threadIdx.x; if(i>=n) return;
  out[i]=(uint8_t)((t[in[i]]>>8)&MASK);
}
// V1: 1 thread per 4 rows -> one packed byte (0.25 B/dec)
__global__ void v1(const uint16_t* __restrict__ t, const uint32_t* __restrict__ in,
                   uint8_t* __restrict__ out, int n){
  int q=blockIdx.x*blockDim.x+threadIdx.x; int i=q*4; if(i>=n) return;
  uint8_t b=0;
  #pragma unroll
  for(int k=0;k<4;k++){ int j=i+k; if(j<n) b |= (uint8_t)(((t[in[j]]>>8)&MASK) << (k*2)); }
  out[q]=b;
}
// V2: + table 2 KiB (L1-resident)
__global__ void v2(const uint16_t* __restrict__ t, const uint32_t* __restrict__ in,
                   uint8_t* __restrict__ out, int n){
  int q=blockIdx.x*blockDim.x+threadIdx.x; int i=q*4; if(i>=n) return;
  uint8_t b=0;
  #pragma unroll
  for(int k=0;k<4;k++){ int j=i+k; if(j<n) b |= (uint8_t)(((t[in[j]&(TBL_SMALL-1)]>>8)&MASK) << (k*2)); }
  out[q]=b;
}
// V3: + persistent grid (320 programs)
__global__ void v3(const uint16_t* __restrict__ t, const uint32_t* __restrict__ in,
                   uint8_t* __restrict__ out, int n){
  int stride=gridDim.x*blockDim.x;
  for(int q=blockIdx.x*blockDim.x+threadIdx.x; q*4<n; q+=stride){
    int i=q*4; uint8_t b=0;
    #pragma unroll
    for(int k=0;k<4;k++){ int j=i+k; if(j<n) b |= (uint8_t)(((t[in[j]&(TBL_SMALL-1)]>>8)&MASK) << (k*2)); }
    out[q]=b;
  }
}
int main(){
  uint16_t* hs=(uint16_t*)malloc(TBL_SMALL*2); uint16_t* hb=(uint16_t*)malloc((size_t)TBL_BIG*2);
  for(int i=0;i<TBL_SMALL;i++) hs[i]=(uint16_t)(i*37);
  for(int i=0;i<TBL_BIG;i++)   hb[i]=(uint16_t)(i*37);
  uint32_t* hin=(uint32_t*)malloc((size_t)N*4);
  srand(5); for(int i=0;i<N;i++) hin[i]=(uint32_t)(rand()%TBL_BIG);  // span 256 KiB
  uint16_t *ds,*db; uint32_t* di; uint8_t* dout;
  cudaMalloc(&ds,TBL_SMALL*2); cudaMalloc(&db,(size_t)TBL_BIG*2);
  cudaMalloc(&di,(size_t)N*4); cudaMalloc(&dout,N);
  cudaMemcpy(ds,hs,TBL_SMALL*2,cudaMemcpyHostToDevice);
  cudaMemcpy(db,hb,(size_t)TBL_BIG*2,cudaMemcpyHostToDevice);
  cudaMemcpy(di,hin,(size_t)N*4,cudaMemcpyHostToDevice);
  cudaEvent_t A,B; cudaEventCreate(&A);cudaEventCreate(&B); float ms;
  int blk=256, gFull=(N+blk-1)/blk, gQ=(N/4+blk-1)/blk, gPersist=320;
  double base=0;
  for(int w=0;w<3;w++){ v0<<<gFull,blk>>>(db,di,dout,N); v1<<<gQ,blk>>>(db,di,dout,N); v2<<<gQ,blk>>>(ds,di,dout,N); v3<<<gPersist,blk>>>(ds,di,dout,N); }
  cudaDeviceSynchronize();
  const char* nm[4]={
    "V0 baseline   (u8 out, 256KiB tbl, full grid)",
    "V1 + packed   (0.25 B/dec)                   ",
    "V2 + table L1 (2 KiB)                        ",
    "V3 + persistent grid (320 programs)          "};
  for(int v=0;v<4;v++){
    cudaEventRecord(A);
    for(int it=0;it<5;it++){
      if(v==0) v0<<<gFull,blk>>>(db,di,dout,N);
      else if(v==1) v1<<<gQ,blk>>>(db,di,dout,N);
      else if(v==2) v2<<<gQ,blk>>>(ds,di,dout,N);
      else v3<<<gPersist,blk>>>(ds,di,dout,N);
    }
    cudaEventRecord(B); cudaEventSynchronize(B); cudaEventElapsedTime(&ms,A,B);
    double r=(double)N*5/(ms/1000.0)/1e9; if(v==0) base=r;
    printf("%s : %8.2f Gdec/s  (%5.2fx)\n", nm[v], r, r/base);
  }
  printf("\nproduct of individual wins would be ~14 x 3.79 x 1.99 = 105x\n");
  return 0;
}
