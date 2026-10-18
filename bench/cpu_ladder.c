// CPU memory ladder: L1 -> L2 -> L3 -> DRAM, pointer chase on a single cycle.
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <time.h>
static inline uint64_t ns(void){ struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t);
  return (uint64_t)t.tv_sec*1000000000ull + t.tv_nsec; }
int main(){
  size_t sizes[] = {4u<<10, 16u<<10, 32u<<10, 128u<<10, 256u<<10, 512u<<10, 1u<<20,
                    2u<<20, 4u<<20, 8u<<20, 16u<<20, 32u<<20, 64u<<20, 128u<<20};
  const char* nm[] = {"4 KiB","16 KiB","32 KiB","128 KiB","256 KiB","512 KiB","1 MiB",
                      "2 MiB","4 MiB","8 MiB","16 MiB","32 MiB","64 MiB","128 MiB"};
  printf("%-9s %12s %12s\n","size","ns/step","est level");
  for(int s=0;s<14;s++){
    size_t bytes=sizes[s]; uint32_t n=bytes/4;
    uint32_t *p=(uint32_t*)malloc((size_t)n*4), *nx=(uint32_t*)malloc((size_t)n*4);
    for(uint32_t i=0;i<n;i++) p[i]=i;
    srand(12345);
    for(uint32_t i=0;i+1<n;i++){ uint32_t j=i+1+(uint32_t)(rand()%(n-1-i));
      uint32_t t=p[i];p[i]=p[j];p[j]=t; }
    for(uint32_t i=0;i<n;i++) nx[p[i]]=p[(i+1)%n];
    uint32_t idx=p[0];
    long steps = 20000000 > (long)n*20 ? (long)n*20 : 20000000;
    if(steps<100000) steps=100000;
    for(long i=0;i<10000;i++) idx=nx[idx];        // warm
    uint64_t t0=ns();
    for(long i=0;i<steps;i++) idx=nx[idx];
    uint64_t t1=ns();
    if(idx==0xdeadbeef) printf("x");
    printf("%-9s %12.2f %12s\n", nm[s], (double)(t1-t0)/steps, "");
    free(p); free(nx);
  }
  return 0;
}
