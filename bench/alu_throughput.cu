// ALU throughput: 8 independent accumulators (ILP) + non-foldable mix.
#include <cstdio>
#include <cstdint>
#include <cuda_runtime.h>
#define MIX32(x) { x ^= x >> 15; x *= 0x5bd1e995u; x ^= x >> 13; }
#define MIX64(x) { x ^= x >> 33; x *= 0xff51afd7ed558ccdULL; x ^= x >> 29; }
__global__ void t_i32(uint32_t*o,int r){
  uint32_t a0=threadIdx.x+1,a1=a0+1,a2=a0+2,a3=a0+3,a4=a0+4,a5=a0+5,a6=a0+6,a7=a0+7;
  for(int k=0;k<r;k++){
    MIX32(a0) MIX32(a1) MIX32(a2) MIX32(a3) MIX32(a4) MIX32(a5) MIX32(a6) MIX32(a7) }
  uint32_t s=a0^a1^a2^a3^a4^a5^a6^a7; if(s==0xdeadbeef) o[0]=s; }
__global__ void t_i64(uint64_t*o,int r){
  uint64_t a0=threadIdx.x+1,a1=a0+1,a2=a0+2,a3=a0+3,a4=a0+4,a5=a0+5,a6=a0+6,a7=a0+7;
  for(int k=0;k<r;k++){
    MIX64(a0) MIX64(a1) MIX64(a2) MIX64(a3) MIX64(a4) MIX64(a5) MIX64(a6) MIX64(a7) }
  uint64_t s=a0^a1^a2^a3^a4^a5^a6^a7; if(s==0xdeadbeef) o[0]=s; }
__global__ void t_f32(float*o,int r){
  float a0=threadIdx.x+1,a1=a0+1,a2=a0+2,a3=a0+3,a4=a0+4,a5=a0+5,a6=a0+6,a7=a0+7;
  for(int k=0;k<r;k++){
    a0=fmaf(a0,1.0000001f,1e-7f); a1=fmaf(a1,1.0000001f,1e-7f);
    a2=fmaf(a2,1.0000001f,1e-7f); a3=fmaf(a3,1.0000001f,1e-7f);
    a4=fmaf(a4,1.0000001f,1e-7f); a5=fmaf(a5,1.0000001f,1e-7f);
    a6=fmaf(a6,1.0000001f,1e-7f); a7=fmaf(a7,1.0000001f,1e-7f); }
  float s=a0+a1+a2+a3+a4+a5+a6+a7; if(s==1e30f) o[0]=s; }
__global__ void t_f64(double*o,int r){
  double a0=threadIdx.x+1,a1=a0+1,a2=a0+2,a3=a0+3,a4=a0+4,a5=a0+5,a6=a0+6,a7=a0+7;
  for(int k=0;k<r;k++){
    a0=fma(a0,1.0000000001,1e-13); a1=fma(a1,1.0000000001,1e-13);
    a2=fma(a2,1.0000000001,1e-13); a3=fma(a3,1.0000000001,1e-13);
    a4=fma(a4,1.0000000001,1e-13); a5=fma(a5,1.0000000001,1e-13);
    a6=fma(a6,1.0000000001,1e-13); a7=fma(a7,1.0000000001,1e-13); }
  double s=a0+a1+a2+a3+a4+a5+a6+a7; if(s==1e30) o[0]=s; }
int main(){
  void*o; cudaMalloc(&o,8);
  int grid=2048,blk=256,reps=2000;
  cudaEvent_t A,B; cudaEventCreate(&A);cudaEventCreate(&B);
  const char*nm[]={"int32","int64","fp32 ","fp64 "};
  double res[4];
  for(int v=0;v<4;v++){
    cudaEventRecord(A);
    for(int it=0;it<3;it++){
      if(v==0) t_i32<<<grid,blk>>>((uint32_t*)o,reps);
      else if(v==1) t_i64<<<grid,blk>>>((uint64_t*)o,reps);
      else if(v==2) t_f32<<<grid,blk>>>((float*)o,reps);
      else t_f64<<<grid,blk>>>((double*)o,reps);
    }
    cudaEventRecord(B); cudaEventSynchronize(B); float ms; cudaEventElapsedTime(&ms,A,B);
    double ops=(double)grid*blk*reps*3*8*3;   // threads*reps*3runs*8acc*3ops
    res[v]=ops/(ms/1000.0)/1e9;
    printf("  %s: %8.1f Gops/s\n", nm[v], res[v]);
  }
  printf("  int64/int32 = %.2f  (Ampere: 2 for 64-bit integer ops)\n", res[1]/res[0]);
  printf("  fp64/fp32   = %.3f  (GA107 consumer: 1/64)\n", res[3]/res[2]);
  return 0;
}
