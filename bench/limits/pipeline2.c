// P3: fused count-only. No per-decision output. Build with dec_precomp.c for enc()/encode_state unused here.
#include <immintrin.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <omp.h>
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec+t.tv_nsec*1e-9;}
static inline uint16_t src(uint32_t i){uint32_t x=i*2654435761u;x^=x>>15;return (uint16_t)x;}
static inline int16_t enc(uint16_t s){int t=s&127,r=(s>>7)&127;return (s>>14)?INT16_MIN:(int16_t)(5*t-4*r);}

int main(int argc,char**argv){
    size_t n=(size_t)1<<(argc>1?atoi(argv[1]):28); int reps=argc>2?atoi(argv[2]):7;
    long nb=(long)(n/32); double best=1e9; unsigned long long total=0;
    for(int k=0;k<reps;k++){
        unsigned long long acc=0; double t0=now();
        #pragma omp parallel for schedule(static) reduction(+:acc)
        for(long b=0;b<nb;b++){
            int16_t buf[32] __attribute__((aligned(64)));
            for(int j=0;j<32;j++) buf[j]=enc(src((uint32_t)(b*32+j)));
            __mmask32 m=_mm512_cmpge_epi16_mask(_mm512_load_si512((const void*)buf),_mm512_set1_epi16(143));
            acc += __builtin_popcount((unsigned)m);
        }
        double d=now()-t0; if(d<best) best=d; total=acc;
    }
    unsigned long long want=0;   // independent CPU recount
    for(size_t i=0;i<n;i++){uint16_t s=src((uint32_t)i); if((s>>14)==0 && (5*(int)(s&127)-4*(int)((s>>7)&127))>=143) want++;}
    printf("threads=%d n=%zu  P3 count-only %.3f s  %.2fe9/s  count %s (%llu vs %llu)\n",
           omp_get_max_threads(),n,best,n/best/1e9, total==want?"MATCH":"MISMATCH", total, want);
    return total!=want;
}
