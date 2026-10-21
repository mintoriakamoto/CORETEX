// Copyright (c) 2026 Jonathan Cook. Three ways to evaluate the shipped rule over a 16-bit state stream:
//  A) compare: per-state integer compare (reference kernel shape)
//  B) bitmap : precomputed 65536-bit approve bitmap, one bit lookup per state
//  C) boundary: per-row threshold T[r] (128 entries), approve iff t >= T[r]
// All three must agree exactly with the float spec on all 65,536 states and on a random stream.
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
static double now(void){struct timespec ts;clock_gettime(CLOCK_MONOTONIC,&ts);return ts.tv_sec+ts.tv_nsec*1e-9;}
static inline int approve_ref(uint32_t s){ int t=s&127,r=(s>>7)&127; return ((s>>14)==0) && (-0.9+4.0*(t/127.0)-3.2*(r/127.0) > 0.0); }
static inline int approve_int(uint32_t s){ int t=s&127,r=(s>>7)&127; return ((s>>14)==0) && (-1143+40*t-32*r > 0); }
static uint8_t T[128];
static uint64_t BM[1024];
int main(int argc, char **argv){
  size_t n = argc>1 ? strtoull(argv[1],0,10) : 200000000ULL;
  // exhaustive correctness of each form against the float spec
  for(int r=0;r<128;r++){ int t=0; while(t<128 && !(-1143+40*t-32*r>0)) t++; T[r]=(uint8_t)t; }
  memset(BM,0,sizeof BM);
  for(uint32_t s=0;s<65536;s++) if(approve_int(s)) BM[s>>6] |= 1ULL<<(s&63);
  int mA=0,mB=0,mC=0; long approvals=0;
  for(uint32_t s=0;s<65536;s++){
    int ref=approve_ref(s); int t=s&127,r=(s>>7)&127;
    int a=approve_int(s); int b=(BM[s>>6]>>(s&63))&1; int c=((s>>14)==0) && (t>=T[r]);
    mA+=a!=ref; mB+=b!=ref; mC+=c!=ref; approvals+=ref;
  }
  printf("exhaustive mismatches vs float spec: compare=%d bitmap=%d boundary=%d (approvals=%ld)\n",mA,mB,mC,approvals);
  uint16_t *in = aligned_alloc(64, n*2); uint64_t x=88172645463325252ULL;
  for(size_t i=0;i<n;i++){ x^=x<<13; x^=x>>7; x^=x<<17; in[i]=(uint16_t)x; }
  // A: compare count
  double bA=1e9; volatile uint64_t sA=0;
  for(int k=0;k<5;k++){ double t0=now(); uint64_t c=0; for(size_t i=0;i<n;i++) c+=approve_int(in[i]); sA=c; double d=now()-t0; if(d<bA)bA=d; }
  // B: bitmap lookup count
  double bB=1e9; volatile uint64_t sB=0;
  for(int k=0;k<5;k++){ double t0=now(); uint64_t c=0; for(size_t i=0;i<n;i++) c+=(BM[in[i]>>6]>>(in[i]&63))&1; sB=c; double d=now()-t0; if(d<bB)bB=d; }
  // C: boundary: count t>=T[r] in 2-bit-free form
  double bC=1e9; volatile uint64_t sC=0;
  for(int k=0;k<5;k++){ double t0=now(); uint64_t c=0; for(size_t i=0;i<n;i++){ uint32_t s=in[i]; int t=s&127,r=(s>>7)&127; c+=((s>>14)==0)&(t>=T[r]); } sC=c; double d=now()-t0; if(d<bC)bC=d; }
  printf("stream n=%zu  counts A=%lu B=%lu C=%lu  %s\n",n,(unsigned long)sA,(unsigned long)sB,(unsigned long)sC, (sA==sB&&sB==sC)?"AGREE":"DISAGREE");
  printf("compare  %7.3f e9/s\nbitmap   %7.3f e9/s  (%.2fx compare)\nboundary %7.3f e9/s  (%.2fx compare)\n",
    n/bA/1e9, n/bB/1e9, bA/bB, n/bC/1e9, bA/bC);
  return (mA||mB||mC||sA!=sB||sB!=sC);
}
