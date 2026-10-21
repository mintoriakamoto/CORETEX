// Fully-vectorized fused count-only. src(i)=i*2654435761 ^ (>>15), low16; enc: flag=>INT16_MIN else 5t-4r; approve L>=143.
#include <immintrin.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <omp.h>
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec+t.tv_nsec*1e-9;}
static inline uint16_t src(uint32_t i){uint32_t x=i*2654435761u;x^=x>>15;return (uint16_t)x;}

// Generate 32 states for base index b32=b*32 into a 32x16-bit vector, then return approval mask.
static inline __mmask32 block_mask(uint32_t base){
    // two halves of 16 consecutive 32-bit indices
    __m512i idxlo=_mm512_add_epi32(_mm512_set1_epi32(base),
        _mm512_setr_epi32(0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15));
    __m512i idxhi=_mm512_add_epi32(idxlo,_mm512_set1_epi32(16));
    const __m512i C=_mm512_set1_epi32((int)2654435761u);
    __m512i hlo=_mm512_mullo_epi32(idxlo,C); hlo=_mm512_xor_epi32(hlo,_mm512_srli_epi32(hlo,15));
    __m512i hhi=_mm512_mullo_epi32(idxhi,C); hhi=_mm512_xor_epi32(hhi,_mm512_srli_epi32(hhi,15));
    // pack low16 of each 32-bit lane into one 32x16 vector, preserving index order
    static const uint16_t pidx[32] __attribute__((aligned(64)))={
        0,2,4,6,8,10,12,14,16,18,20,22,24,26,28,30,
        32,34,36,38,40,42,44,46,48,50,52,54,56,58,60,62};
    __m512i s=_mm512_permutex2var_epi16(hlo,_mm512_load_si512((const void*)pidx),hhi);
    __m512i t=_mm512_and_si512(s,_mm512_set1_epi16(127));
    __m512i r=_mm512_and_si512(_mm512_srli_epi16(s,7),_mm512_set1_epi16(127));
    __m512i L=_mm512_sub_epi16(_mm512_add_epi16(_mm512_slli_epi16(t,2),t),  // 5t = 4t+t
                               _mm512_slli_epi16(r,2));                      // -4r
    __mmask32 flagged=_mm512_cmpneq_epi16_mask(_mm512_srli_epi16(s,14),_mm512_setzero_si512());
    __mmask32 appr=_mm512_cmpge_epi16_mask(L,_mm512_set1_epi16(143));
    return appr & ~flagged;
}
int main(int argc,char**argv){
    size_t n=(size_t)1<<(argc>1?atoi(argv[1]):28); int reps=argc>2?atoi(argv[2]):7;
    long nb=(long)(n/32); double best=1e9; unsigned long long total=0;
    for(int k=0;k<reps;k++){
        unsigned long long acc=0; double t0=now();
        #pragma omp parallel for schedule(static, CHUNK) reduction(+:acc)
        for(long b=0;b<nb;b++) acc+=__builtin_popcount((unsigned)block_mask((uint32_t)(b*32)));
        double d=now()-t0; if(d<best) best=d; total=acc;
    }
    unsigned long long want=0;
    for(size_t i=0;i<n;i++){uint16_t s=src((uint32_t)i); if((s>>14)==0 && (5*(int)(s&127)-4*(int)((s>>7)&127))>=143) want++;}
    printf("threads=%d n=%zu  vecprod %.3f s  %.2fe9/s  count %s (%llu vs %llu)\n",
           omp_get_max_threads(),n,best,n/best/1e9, total==want?"MATCH":"MISMATCH", total, want);
    return total!=want;
}
