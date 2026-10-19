// Push-the-limits: (a) 1-bit packed output, (b) fused ALU ceiling (no memory), (c) threshold-table form.
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <omp.h>
static double now(void){struct timespec ts;clock_gettime(CLOCK_MONOTONIC,&ts);return ts.tv_sec+ts.tv_nsec*1e-9;}
static inline int dec(uint16_t s){int16_t t=s&127,r=(s>>7)&127;return ((s>>14)==0)&((int16_t)(40*t-32*r-1143)>0);}
static uint8_t T[128]; // approve iff t >= T[r]
static inline int dec_tab(uint16_t s){return ((s>>14)==0)&((s&127)>=T[(s>>7)&127]);}
static volatile uint64_t sink;
int main(){
  for(int r=0;r<128;r++){int t=0;while(t<128&&!(40*t-32*r>1143))t++;T[r]=t;}
  int m=0;for(uint32_t s=0;s<65536;s++)m+=dec_tab(s)!=dec(s);
  printf("threshold table (128 B) vs arithmetic: %d / 65536 mismatches\n",m);
  size_t n=400000000ULL;uint16_t*in=aligned_alloc(64,n*2);uint8_t*o8=aligned_alloc(64,n);uint64_t*o1=aligned_alloc(64,n/8);
  uint64_t x=88172645463325252ULL;for(size_t i=0;i<n;i++){x^=x<<13;x^=x>>7;x^=x<<17;in[i]=(uint16_t)x;}
  double b8=1e9,b1=1e9,bf=1e9,bt=1e9;
  for(int k=0;k<7;k++){double t0=now(),d;
    #pragma omp parallel for schedule(static)
    for(size_t i=0;i<n;i++)o8[i]=dec(in[i]);
    d=now()-t0;if(d<b8)b8=d;
    t0=now();
    #pragma omp parallel for schedule(static)
    for(size_t w=0;w<n/64;w++){uint64_t v=0;const uint16_t*p=in+w*64;for(int j=0;j<64;j++)v|=(uint64_t)dec(p[j])<<j;o1[w]=v;}
    d=now()-t0;if(d<b1)b1=d;
    t0=now();
    #pragma omp parallel for schedule(static)
    for(size_t i=0;i<n;i++)o8[i]=dec_tab(in[i]);
    d=now()-t0;if(d<bt)bt=d;
    // fused: states generated in-register (stands in for a producer kernel), nothing read from memory
    t0=now();uint64_t c=0;
    #pragma omp parallel for reduction(+:c) schedule(static)
    for(size_t i=0;i<n*4;i++)c+=dec((uint16_t)(i*40503u));
    sink=c;d=(now()-t0)/4;if(d<bf)bf=d;}
  // verify packed == byte output
  size_t bad=0;for(size_t i=0;i<n;i++)bad+=((o1[i/64]>>(i%64))&1)!=dec(in[i]);
  printf("u8 out   (3 B/dec)    %6.2fe9/s\n",n/b8/1e9);
  printf("1-bit out(2.125 B/dec)%6.2fe9/s  %.2fx   packed mismatches: %zu\n",n/b1/1e9,b8/b1,bad);
  printf("table T[r] (u8 out)   %6.2fe9/s  %.2fx\n",n/bt/1e9,b8/bt);
  printf("fused, no memory      %6.2fe9/s  %.2fx  <- ALU ceiling\n",n/bf/1e9,b8/bf);
}
