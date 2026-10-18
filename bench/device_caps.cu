#include <cstdio>
#include <cuda_runtime.h>
int main(){
  cudaDeviceProp p; cudaGetDeviceProperties(&p,0);
  printf("SM count              : %d\n", p.multiProcessorCount);
  printf("regs per SM           : %d\n", p.regsPerMultiprocessor);
  printf("shared mem per SM     : %zu KiB\n", p.sharedMemPerMultiprocessor/1024);
  printf("shared mem per block  : %zu KiB\n", p.sharedMemPerBlock/1024);
  printf("L2 cache              : %d MiB\n", p.l2CacheSize/(1024*1024));
  printf("constant mem          : %zu KiB\n", p.totalConstMem/1024);
  printf("global mem            : %.2f GiB\n", p.totalGlobalMem/1073741824.0);
  printf("max threads/SM        : %d\n", p.maxThreadsPerMultiProcessor);
  printf("--- computed totals ---\n");
  printf("total register file   : %.2f MiB\n", (double)p.regsPerMultiprocessor*4.0*p.multiProcessorCount/1048576.0);
  printf("total L1/SMEM         : %.2f MiB\n", (double)p.sharedMemPerMultiprocessor*p.multiProcessorCount/1048576.0);
  return 0;
}
