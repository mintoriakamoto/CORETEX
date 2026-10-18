// Does the L2 cliff govern KERNEL BOUNDARIES, not just lookup tables?
// Chain of K passes over an intermediate of size S: fused (1 launch) vs chained (K launches).
#include <cstdio>
#include <cstdint>
#include <cuda_runtime.h>

__global__ void pass(float* __restrict__ b, int n){
  for(int i=blockIdx.x*blockDim.x+threadIdx.x; i<n; i+=gridDim.x*blockDim.x)
    b[i]=b[i]*1.0000001f+1e-7f;
}
// fused: same K passes, one launch
__global__ void fused(float* __restrict__ b, int n, int K){
  for(int i=blockIdx.x*blockDim.x+threadIdx.x; i<n; i+=gridDim.x*blockDim.x){
    float x=b[i];
    for(int k=0;k<K;k++) x=x*1.0000001f+1e-7f;
    b[i]=x; }
}
int main(){
  size_t sizes[]={(1u<<20),(4u<<20),(8u<<20),(16u<<20),(24u<<20),(32u<<20),(64u<<20),(128u<<20)};
  const char* nm[]={"1 MB","4 MB","8 MB","16 MB","24 MB","32 MB","64 MB","128 MB"};
  int K=32;
  printf("%-8s %12s %12s %12s %10s\n","S","chain ns/pass","fused ns/pass","boundary ns","chain/fused");
  for(int s=0;s<8;s++){
    size_t bytes=sizes[s]; int n=bytes/4;
    float*b; cudaMalloc(&b,bytes); cudaMemset(b,0,bytes);
    int grid=1024;
    // warm
    pass<<<grid,256>>>(b,n); fused<<<grid,256>>>(b,n,K); cudaDeviceSynchronize();
    cudaEvent_t A,B; cudaEventCreate(&A);cudaEventCreate(&B);
    int R=5;
    cudaEventRecord(A);
    for(int r=0;r<R;r++) for(int k=0;k<K;k++) pass<<<grid,256>>>(b,n);
    cudaEventRecord(B); cudaEventSynchronize(B); float ms1; cudaEventElapsedTime(&ms1,A,B);
    cudaEventRecord(A);
    for(int r=0;r<R;r++) fused<<<grid,256>>>(b,n,K);
    cudaEventRecord(B); cudaEventSynchronize(B); float ms2; cudaEventElapsedTime(&ms2,A,B);
    double passes=(double)R*K;
    double chain_ns=ms1*1e6/passes, fused_ns=ms2*1e6/passes;
    double boundary_ns=(ms1-ms2)*1e6/passes;   // extra per pass from being separate launches
    printf("%-8s %12.1f %12.1f %12.1f %10.2f\n",nm[s],chain_ns,fused_ns,boundary_ns,ms1/ms2);
    cudaFree(b);
  }
  return 0;
}
