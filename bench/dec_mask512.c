// AVX-512BW: the compare instruction emits the decision bits directly (32 decisions -> one 32-bit mask).
#include <immintrin.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <omp.h>
static double now(void){struct timespec ts;clock_gettime(CLOCK_MONOTONIC,&ts);return ts.tv_sec+ts.tv_nsec*1e-9;}
static inline int dec(uint16_t s){int t=s&127,r=(s>>7)&127;return ((s>>14)==0)&(-1143+40*t-32*r>0);}
static inline __mmask32 dec32(__m512i s){
  const __m512i m7=_mm512_set1_epi16(127);
  __m512i t=_mm512_and_si512(s,m7), r=_mm512_and_si512(_mm512_srli_epi16(s,7),m7);
  __m512i z=_mm512_sub_epi16(_mm512_mullo_epi16(t,_mm512_set1_epi16(5)),_mm512_slli_epi16(r,2)); // 5t-4r
  __mmask32 ok=_mm512_cmpgt_epi16_mask(z,_mm512_set1_epi16(142));                               // >=143
  return ok & _mm512_cmplt_epu16_mask(s,_mm512_set1_epi16(1<<14));                               // blk==0
}
static volatile uint64_t sink;
int main(){
  size_t n=400000000ULL;uint16_t*in=aligned_alloc(64,n*2);uint32_t*o1=aligned_alloc(64,n/8);uint8_t*o8=aligned_alloc(64,n);
  uint64_t x=88172645463325252ULL;for(size_t i=0;i<n;i++){x^=x<<13;x^=x>>7;x^=x<<17;in[i]=(uint16_t)x;}
  double b1=1e9,bc=1e9,bp=1e9;
  for(int k=0;k<7;k++){double t0=now(),d;
    #pragma omp parallel for schedule(static)
    for(size_t w=0;w<n/32;w++)o1[w]=dec32(_mm512_load_si512(in+w*32));
    d=now()-t0;if(d<b1)b1=d;
    t0=now();uint64_t c=0;
    #pragma omp parallel for reduction(+:c) schedule(static)
    for(size_t w=0;w<n/32;w++)c+=__builtin_popcount(dec32(_mm512_load_si512(in+w*32)));
    sink=c;d=now()-t0;if(d<bc)bc=d;
    t0=now();
    #pragma omp parallel for schedule(static)
    for(size_t i=0;i<n;i++)o8[i]=(uint8_t)in[i];
    d=now()-t0;if(d<bp)bp=d;}
  size_t bad=0,ref=0;for(size_t i=0;i<n;i++){int d=dec(in[i]);ref+=d;bad+=((o1[i/32]>>(i%32))&1)!=d;}
  int m=0;for(uint32_t s=0;s<65536;s+=32){uint16_t v[32];for(int j=0;j<32;j++)v[j]=s+j;
    __mmask32 k=dec32(_mm512_loadu_si512(v));for(int j=0;j<32;j++)m+=((k>>j)&1)!=dec(s+j);}
  printf("exhaustive %d/65536 | stream mismatches %zu\n",m,bad);
  printf("copy baseline (3 B)        %6.2fe9/s\n",n/bp/1e9);
  printf("1-bit packed (2.125 B/dec) %6.2fe9/s  %.1f GB/s\n",n/b1/1e9,2.125*n/b1/1e9);
  printf("count-only   (2 B/dec)     %6.2fe9/s  %.1f GB/s\n",n/bc/1e9,2.0*n/bc/1e9);
}
