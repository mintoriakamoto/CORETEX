// The kernel boundary: what does it cost to HAVE a kernel, vs to run one?
#include <cstdio>
#include <cstdint>
#include <cuda_runtime.h>

__global__ void empty(){ }
__global__ void tiny(float*o,float v){ o[threadIdx.x]=v*2.0f; }
__global__ void work(float*o,float v,int n){ int i=blockIdx.x*blockDim.x+threadIdx.x;
  if(i<n){ float x=v; 
#pragma unroll
    for(int k=0;k<16;k++) x=x*1.0000001f+1e-7f;
    o[i]=x; } }

int main(){
  float *o; cudaMalloc(&o,1<<22);
  cudaEvent_t A,B; cudaEventCreate(&A); cudaEventCreate(&B);
  int N=10000;
  // warm
  for(int i=0;i<1000;i++) empty<<<1,1>>>();
  cudaDeviceSynchronize();
  cudaEventRecord(A);
  for(int i=0;i<N;i++) empty<<<1,1>>>();
  cudaEventRecord(B); cudaEventSynchronize(B);
  float ms; cudaEventElapsedTime(&ms,A,B);
  printf("empty kernel launch      : %.3f us each (%d launches, %.2f ms)\n", ms*1000.0/N, N, ms);

  // 1000 tiny kernels vs 1 kernel doing the same work
  int K=1000, per=1024;
  cudaEventRecord(A);
  for(int i=0;i<K;i++) tiny<<<1,per>>>(o,(float)i);
  cudaEventRecord(B); cudaEventSynchronize(B);
  float ms1; cudaEventElapsedTime(&ms1,A,B);

  cudaEventRecord(A);
  work<<<K*per/256,256>>>(o,1.0f,K*per);
  cudaEventRecord(B); cudaEventSynchronize(B);
  float ms2; cudaEventElapsedTime(&ms2,A,B);

  printf("1000 small kernels       : %.3f ms  (%.3f us per kernel)\n", ms1, ms1*1000.0/K);
  printf("1 fused kernel same work : %.3f ms\n", ms2);
  printf("boundary cost            : %.2fx\n", ms1/ms2);
  return 0;
}
