#include <immintrin.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <omp.h>
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec+t.tv_nsec*1e-9;}
#define K 0x9E37u
static inline uint16_t ref_round(uint16_t x, uint16_t y){ x=(uint16_t)(x+K); x=(uint16_t)(((x<<7)|(x>>9)))^y; y=(uint16_t)(y+x); return (uint16_t)(x^y); }
static inline uint16_t ref_round_wrong(uint16_t x, uint16_t y){ x=(uint16_t)(x+K+1); x=(uint16_t)(((x<<7)|(x>>9)))^y; y=(uint16_t)(y+x); return (uint16_t)(x^y); }
static inline __m512i vec_round(__m512i x, __m512i y){
    x=_mm512_add_epi16(x,_mm512_set1_epi16((short)K));
    x=_mm512_xor_si512(_mm512_or_si512(_mm512_slli_epi16(x,7),_mm512_srli_epi16(x,9)),y);
    y=_mm512_add_epi16(y,x);
    return _mm512_xor_si512(x,y);
}
int main(int argc,char**argv){
    size_t n=(size_t)1<<(argc>1?atoi(argv[1]):28); int reps=argc>2?atoi(argv[2]):5;
    uint16_t*X=aligned_alloc(64,n*2),*Y=aligned_alloc(64,n*2),*O=aligned_alloc(64,n*2),*Q=aligned_alloc(64,n*2);
    uint64_t s=88172645463325252ull; for(size_t i=0;i<n;i++){s^=s<<13;s^=s>>7;s^=s<<17;X[i]=(uint16_t)s;s^=s<<13;s^=s>>7;s^=s<<17;Y[i]=(uint16_t)s;}
    /* exactness: vector round vs scalar reference on all 65536 x-values with fixed y pattern (lane-wise) */
    int mism=0, wrong=0;
    for(uint32_t v=0;v<65536;v+=32){
        uint16_t xs[32],ys[32],vo[32];
        for(int j=0;j<32;j++){xs[j]=(uint16_t)(v+j); ys[j]=(uint16_t)(v*3+j*7);}
        __m512i o=vec_round(_mm512_loadu_si512(xs),_mm512_loadu_si512(ys));
        _mm512_storeu_si512(vo,o);
        for(int j=0;j<32;j++){ mism+= vo[j]!=ref_round(xs[j],ys[j]); wrong+= vo[j]!=ref_round_wrong(xs[j],ys[j]); }
    }
    double bc=1e9,bd=1e9;
    for(int k=0;k<reps;k++){
        double t0=now();
        #pragma omp parallel for schedule(static)
        for(size_t i=0;i<n;i++) O[i]=X[i];
        double d=now()-t0; if(d<bc)bc=d;
        t0=now();
        #pragma omp parallel for schedule(static)
        for(long b=0;b<(long)(n/32);b++) _mm512_storeu_si512(Q+b*32,vec_round(_mm512_loadu_si512(X+b*32),_mm512_loadu_si512(Y+b*32)));
        d=now()-t0; if(d<bd)bd=d;
    }
    printf("ARX round: mism %d/65536 (expect 0)  must-fail mism %d (expect >0)  ratio %.3fx copy  %s\n",
           mism,wrong,bd/bc,(bd/bc)<1.3?"COPY-CLASS":"SLOW");
    return 0;
}
