// SMEM bandwidth: conflict-free (stride 1) vs broadcast vs random. Settles the "19 TB/s" claim.
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <cuda_runtime.h>
const int N = 4096;   // 16 KiB of u32 in SMEM
__global__ void bw_conflict_free(uint64_t* out, int reps){
  __shared__ uint32_t s[N];
  for(int j=threadIdx.x;j<N;j+=blockDim.x) s[j]=j;
  __syncthreads();
  uint32_t acc=0;
  for(int r=0;r<reps;r++) acc += s[threadIdx.x + (r&1)];   // each thread its own bank
  if(acc==0xdeadbeef) out[0]=acc;
}
__global__ void bw_broadcast(uint64_t* out, int reps){
  __shared__ uint32_t s[N];
  for(int j=threadIdx.x;j<N;j+=blockDim.x) s[j]=j;
  __syncthreads();
  uint32_t acc=0;
  for(int r=0;r<reps;r++) acc += s[0];                     // all threads same address
  if(acc==0xdeadbeef) out[0]=acc;
}
__global__ void bw_random(uint64_t* out, int reps, uint32_t mask){
  __shared__ uint32_t s[N];
  for(int j=threadIdx.x;j<N;j+=blockDim.x) s[j]=j;
  __syncthreads();
  uint32_t acc=0, i=threadIdx.x;
  for(int r=0;r<reps;r++){ i = s[(i+r)&mask]; acc += i; }  // dependent random-ish
  if(acc==0xdeadbeef) out[0]=acc;
}
int main(){
  uint64_t* o; cudaMalloc(&o,8);
  int blk=256, grid=20*8, reps=20000;
  cudaEvent_t A,B; cudaEventCreate(&A);cudaEventCreate(&B); float ms;
  const char* nm[3]={"conflict-free","broadcast    ","random dep.  "};
  for(int v=0;v<3;v++){
    cudaEventRecord(A);
    for(int it=0;it<3;it++){
      if(v==0) bw_conflict_free<<<grid,blk>>>(o,reps);
      else if(v==1) bw_broadcast<<<grid,blk>>>(o,reps);
      else bw_random<<<grid,blk>>>(o,reps,N-1);
    }
    cudaEventRecord(B); cudaEventSynchronize(B); cudaEventElapsedTime(&ms,A,B);
    double bytes=(double)grid*blk*reps*4*3;
    printf("%s: %8.1f GB/s  (%.2f TB/s)\n", nm[v], bytes/(ms/1000.0)/1e9, bytes/(ms/1000.0)/1e12);
  }
  printf("\ntheoretical: 32 banks x 4 B x 20 SM x 2.3 GHz = %.1f TB/s\n", 32.0*4*20*2.3e9/1e12);
  return 0;
}
