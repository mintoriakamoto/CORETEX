#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <cuda_runtime.h>
#define TBL 32768
__global__ void g(const uint8_t* __restrict__ t,const uint32_t* __restrict__ in,
                  uint8_t* __restrict__ o,int n){
  for(int i=blockIdx.x*blockDim.x+threadIdx.x;i<n;i+=gridDim.x*blockDim.x) o[i]=__ldg(&t[in[i]]); }
int main(int argc,char**argv){
  int N=atoi(argv[1]);
  uint8_t* ht=(uint8_t*)malloc(TBL); for(int i=0;i<TBL;i++) ht[i]=(uint8_t)(i*7);
  uint32_t* hin=(uint32_t*)malloc((size_t)N*4); srand(5);
  for(int i=0;i<N;i++) hin[i]=(uint32_t)(rand()%TBL);
  uint8_t*dt,*do_; uint32_t*di;
  cudaMalloc(&dt,TBL);cudaMalloc(&di,(size_t)N*4);cudaMalloc(&do_,N);
  cudaMemcpy(dt,ht,TBL,cudaMemcpyHostToDevice);
  cudaMemcpy(di,hin,(size_t)N*4,cudaMemcpyHostToDevice);
  int blk=256, grid=(N+blk-1)/blk; if(grid>1024) grid=1024;
  for(int w=0;w<3;w++) g<<<grid,blk>>>(dt,di,do_,N);
  cudaDeviceSynchronize();
  cudaEvent_t A,B;cudaEventCreate(&A);cudaEventCreate(&B);float ms;double best=1e30;
  for(int r=0;r<5;r++){ cudaEventRecord(A); g<<<grid,blk>>>(dt,di,do_,N);
    cudaEventRecord(B);cudaEventSynchronize(B);cudaEventElapsedTime(&ms,A,B);
    if(ms<best) best=ms; }
  printf("GPU %d: %.2f Ggather/s (%.1f us total)\n", N, (double)N/(best/1000.0)/1e9, best*1000.0);
  return 0;
}
