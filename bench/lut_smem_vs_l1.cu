// 64 KiB LUT: SMEM vs L1-resident gather, PERSISTENT blocks so the LUT loads once per block.
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <cuda_runtime.h>

const int LUT_ENTRIES = 65536;
const int LUT_BYTES   = LUT_ENTRIES;

__global__ void g_global(const uint8_t* __restrict__ lut, const uint32_t* __restrict__ idx,
                         uint64_t* __restrict__ out, int n){
  for(int i=blockIdx.x*blockDim.x+threadIdx.x; i<n; i+=gridDim.x*blockDim.x)
    out[i]=lut[idx[i]];
}
extern __shared__ uint8_t s_lut[];
__global__ void g_smem(const uint8_t* __restrict__ lut, const uint32_t* __restrict__ idx,
                       uint64_t* __restrict__ out, int n){
  for(int j=threadIdx.x;j<LUT_ENTRIES;j+=blockDim.x) s_lut[j]=lut[j];
  __syncthreads();
  for(int i=blockIdx.x*blockDim.x+threadIdx.x; i<n; i+=gridDim.x*blockDim.x)
    out[i]=s_lut[idx[i]];
}
int main(){
  const int N=1<<22;
  uint8_t* hlut=(uint8_t*)malloc(LUT_BYTES);
  for(int i=0;i<LUT_ENTRIES;i++) hlut[i]=(uint8_t)(i*7+3);
  uint32_t* hidx=(uint32_t*)malloc((size_t)N*4);
  srand(11); for(int i=0;i<N;i++) hidx[i]=rand()%LUT_ENTRIES;
  uint8_t *dlut; uint32_t *didx; uint64_t *dout;
  cudaMalloc(&dlut,LUT_BYTES); cudaMalloc(&didx,(size_t)N*4); cudaMalloc(&dout,(size_t)N*8);
  cudaMemcpy(dlut,hlut,LUT_BYTES,cudaMemcpyHostToDevice);
  cudaMemcpy(didx,hidx,(size_t)N*4,cudaMemcpyHostToDevice);
  cudaFuncSetAttribute(g_smem, cudaFuncAttributeMaxDynamicSharedMemorySize, LUT_BYTES);
  cudaEvent_t A,B; cudaEventCreate(&A);cudaEventCreate(&B); float ms;
  int blk=256;
  int grids[]={160, 320, 1280};
  printf("%-8s %14s %14s %10s\n","blocks","L1 Ggather/s","SMEM Ggather/s","SMEM/L1");
  for(int gi=0;gi<3;gi++){
    int grid=grids[gi];
    g_global<<<grid,blk>>>(dlut,didx,dout,N); cudaDeviceSynchronize();
    g_smem<<<grid,blk,LUT_BYTES>>>(dlut,didx,dout,N); cudaDeviceSynchronize();
    double r[2];
    for(int v=0;v<2;v++){
      cudaEventRecord(A);
      for(int it=0;it<5;it++){
        if(v==0) g_global<<<grid,blk>>>(dlut,didx,dout,N);
        else     g_smem<<<grid,blk,LUT_BYTES>>>(dlut,didx,dout,N);
      }
      cudaEventRecord(B); cudaEventSynchronize(B); cudaEventElapsedTime(&ms,A,B);
      r[v]=(double)N*5/(ms/1000.0)/1e9;
    }
    printf("%-8d %14.2f %14.2f %10.3f\n", grid, r[0], r[1], r[1]/r[0]);
  }
  return 0;
}
