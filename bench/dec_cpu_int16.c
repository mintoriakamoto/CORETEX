// int16-lane variant of the decision kernel; build with -O3 -march=native -mprefer-vector-width=512 -fopenmp
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <omp.h>
static double now(void){struct timespec ts;clock_gettime(CLOCK_MONOTONIC,&ts);return ts.tv_sec+ts.tv_nsec*1e-9;}
static inline uint8_t dec16(uint16_t s){
  int16_t t=s&127, r=(s>>7)&127;
  int16_t Z=(int16_t)(40*t-32*r-1143);
  return (uint8_t)(((s>>14)==0)&(Z>0));
}
int main(){size_t n=400000000ULL;uint16_t*in=aligned_alloc(64,n*2);uint8_t*out=aligned_alloc(64,n);
 uint64_t x=88172645463325252ULL;for(size_t i=0;i<n;i++){x^=x<<13;x^=x>>7;x^=x<<17;in[i]=(uint16_t)x;}
 int m=0;for(uint32_t s=0;s<65536;s++){int t=s&127,r=(s>>7)&127;m+=dec16(s)!=((s>>14==0)&&(-0.9+4.0*(t/127.0)-3.2*(r/127.0)>0));}
 double bc=1e9,bd=1e9;
 for(int k=0;k<7;k++){double t0=now();
  #pragma omp parallel for schedule(static)
  for(size_t i=0;i<n;i++)out[i]=(uint8_t)in[i];
  double d=now()-t0;if(d<bc)bc=d;
  t0=now();
  #pragma omp parallel for schedule(static)
  for(size_t i=0;i<n;i++)out[i]=dec16(in[i]);
  d=now()-t0;if(d<bd)bd=d;}
 printf("int16: %d/65536 mism | copy %.2fe9/s | decide %.2fe9/s (%.1f GB/s) | %.2fx copy\n",m,n/bc/1e9,n/bd/1e9,3.0*n/bd/1e9,bd/bc);}
