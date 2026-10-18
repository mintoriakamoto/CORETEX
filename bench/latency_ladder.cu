// True single-cycle pointer chase: Sattolo shuffle -> one cycle of length n.
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <cuda_runtime.h>

__global__ void chase(const uint32_t *nxt, uint32_t start, int steps,
                      unsigned long long *out, volatile uint32_t *sink){
  uint32_t idx = start;
  unsigned long long t0 = clock64();
  for(int i=0;i<steps;i++) idx = __ldg(&nxt[idx]);
  unsigned long long t1 = clock64();
  *sink = idx;
  out[0] = t1-t0;
}
int main(){
  size_t sizes[] = {4u<<10, 64u<<10, 256u<<10, 2u<<20, 8u<<20, 32u<<20, 128u<<20, 512u<<20};
  const char* names[] = {"4 KiB","64 KiB","256 KiB","2 MiB","8 MiB","32 MiB","128 MiB","512 MiB"};
  int steps = 200000;
  printf("%-10s %14s %10s\n","size","cycles/step","ns/step");
  for(int s=0;s<8;s++){
    size_t bytes = sizes[s]; uint32_t n = bytes/4;
    uint32_t *perm = (uint32_t*)malloc((size_t)n*4);
    uint32_t *nxt  = (uint32_t*)malloc((size_t)n*4);
    for(uint32_t i=0;i<n;i++) perm[i]=i;
    srand(12345);
    for(uint32_t i=0;i+1<n;i++){            // Sattolo: single cycle
      uint32_t j = i + 1 + (uint32_t)(rand() % (n-1-i));
      uint32_t t=perm[i]; perm[i]=perm[j]; perm[j]=t;
    }
    for(uint32_t i=0;i<n;i++) nxt[perm[i]] = perm[(i+1)%n];
    uint32_t *d; cudaMalloc(&d,bytes);
    cudaMemcpy(d,nxt,bytes,cudaMemcpyHostToDevice);
    unsigned long long *o; uint32_t *sk; cudaMalloc(&o,8); cudaMalloc(&sk,4);
    chase<<<1,1>>>(d,perm[0],steps,o,sk);
    cudaError_t e=cudaDeviceSynchronize();
    if(e){printf("%-10s ERR %s\n",names[s],cudaGetErrorString(e));}
    else{
      unsigned long long cyc; cudaMemcpy(&cyc,o,8,cudaMemcpyDeviceToHost);
      double cps=(double)cyc/steps;
      printf("%-10s %14.1f %10.1f\n",names[s],cps,cps/3.105);
    }
    cudaFree(d);cudaFree(o);cudaFree(sk); free(perm); free(nxt);
  }
  return 0;
}
