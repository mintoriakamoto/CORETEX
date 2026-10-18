// GPU SMEM + ALU: complete the ladder. Contended run - shape only.
#include <cstdio>
#include <cstdint>
#include <cuda_runtime.h>

// SMEM latency: pointer chase inside shared memory
__global__ void smem_lat(unsigned long long*out, int n, int steps, volatile int*sink){
  extern __shared__ int s[];
  for(int i=threadIdx.x;i<n;i+=blockDim.x) s[i]=(i+1)%n;
  __syncthreads();
  int idx=0; unsigned long long t0=clock64();
  for(int i=0;i<steps;i++) idx=s[idx];
  unsigned long long t1=clock64();
  *sink=idx; if(threadIdx.x==0) out[0]=t1-t0;
}
// ALU throughput: dependent chains, N ops per thread
#define CHAIN(T,NAME,OP) __global__ void NAME(T*o,int r){ T x=(T)threadIdx.x+1; \
  for(int k=0;k<r;k++){ \
    _Pragma("unroll") for(int i=0;i<64;i++){ x=OP; } } \
  if(x==(T)0xdead) o[0]=x; }
CHAIN(int32_t, alu_i32, x*1664525+1013904223)
CHAIN(int64_t, alu_i64, x*6364136223846793005LL+1442695040888963407LL)
CHAIN(float,   alu_f32, fmaf(x,1.0000001f,1e-7f))
CHAIN(double,  alu_f64, fma(x,1.0000000001,1e-13))

int main(){
  volatile int*sink; cudaMalloc((void**)&sink,4);
  unsigned long long*o; cudaMalloc(&o,8);
  printf("=== SMEM latency (pointer chase in shared) ===\n");
  int sizes[]={1024,4096,8192,16384};  // 4 KiB .. 64 KiB
  for(int s=0;s<4;s++){
    int n=sizes[s]; int steps=200000;
    smem_lat<<<1,256,n*4>>>(o,n,steps,sink); cudaDeviceSynchronize();
    unsigned long long cyc; cudaMemcpy(&cyc,o,8,cudaMemcpyDeviceToHost);
    printf("  %5d B (%2d KiB): %6.1f cycles  %5.1f ns\n", n*4, n*4/1024, (double)cyc/steps, (double)cyc/steps/3.105);
  }
  printf("=== ALU throughput (dependent chain, 64 ops/iter) ===\n");
  int grid=2048,blk=256,reps=200;
  cudaEvent_t A,B; cudaEventCreate(&A);cudaEventCreate(&B);
  const char*nm[]={"int32","int64","fp32 ","fp64 "};
  for(int v=0;v<4;v++){
    cudaEventRecord(A);
    for(int it=0;it<3;it++){
      if(v==0) alu_i32<<<grid,blk>>>((int32_t*)o,reps);
      else if(v==1) alu_i64<<<grid,blk>>>((int64_t*)o,reps);
      else if(v==2) alu_f32<<<grid,blk>>>((float*)o,reps);
      else alu_f64<<<grid,blk>>>((double*)o,reps);
    }
    cudaEventRecord(B); cudaEventSynchronize(B); float ms; cudaEventElapsedTime(&ms,A,B);
    double ops=(double)grid*blk*reps*64*3;
    printf("  %s: %8.2f Gops/s  (%.2f ops/ns)\n", nm[v], ops/(ms/1000.0)/1e9, ops/(ms*1e6));
  }
  return 0;
}
