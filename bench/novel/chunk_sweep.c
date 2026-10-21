// Copyright (c) 2026 Jonathan Cook. CPU analogue of the GPU block-size sweep: work chunk = 256 or 512 states.
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
static double now(void){struct timespec ts;clock_gettime(CLOCK_MONOTONIC,&ts);return ts.tv_sec+ts.tv_nsec*1e-9;}
static inline int dec(uint32_t s){int t=s&127,r=(s>>7)&127;return ((s>>14)==0)&(-1143+40*t-32*r>0);}
int main(void){
  size_t n=200000000ULL; uint16_t*in=aligned_alloc(64,n*2); uint64_t x=88172645463325252ULL;
  for(size_t i=0;i<n;i++){x^=x<<13;x^=x>>7;x^=x<<17;in[i]=(uint16_t)x;}
  long ref=0; for(size_t i=0;i<n;i++) ref+=dec(in[i]);
  int chunks[]={256,512,1024,2048,4096,8192};
  for(int c=0;c<6;c++){
    size_t C=chunks[c]; double best=1e9; long cnt=0;
    for(int k=0;k<5;k++){
      double t0=now(); long acc=0;
      for(size_t base=0;base<n;base+=C){ size_t end=base+C<n?base+C:n; long part=0;
        for(size_t i=base;i<end;i++) part+=dec(in[i]); acc+=part; }
      double d=now()-t0; if(d<best)best=d; cnt=acc;
    }
    printf("chunk=%5zu  %6.3f e9/s  count %s\n",C,n/best/1e9,cnt==ref?"OK":"MISMATCH");
  }
}
