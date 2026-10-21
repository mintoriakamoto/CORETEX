#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <omp.h>
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec+t.tv_nsec*1e-9;}
static inline int P(uint16_t s){return (__builtin_clz((unsigned)s|1u)-16)>=3;}   /* clz16 = clz32 - 16 */
static inline int P_wrong(uint16_t s){return s<8193;}                           /* must-fail variant */
int main(int argc,char**argv){
    size_t n=(size_t)1<<(argc>1?atoi(argv[1]):28);int reps=argc>2?atoi(argv[2]):5;
    uint16_t*in=aligned_alloc(64,n*2);uint8_t*out=aligned_alloc(64,n);
    uint64_t x=88172645463325252ull;for(size_t i=0;i<n;i++){x^=x<<13;x^=x>>7;x^=x<<17;in[i]=(uint16_t)x;}
    int mism=0,count=0,mism_wrong=0;
    for(uint32_t s=0;s<65536;s++){int ref=s<8192; int got=P((uint16_t)s); count+=got; mism+=got!=ref; mism_wrong+=P_wrong((uint16_t)s)!=ref;}
    double bc=1e9,bd=1e9;
    for(int k=0;k<reps;k++){
        double t0=now();
        #pragma omp parallel for schedule(static)
        for(size_t i=0;i<n;i++)out[i]=(uint8_t)in[i];
        double d=now()-t0;if(d<bc)bc=d;
        t0=now();
        #pragma omp parallel for schedule(static)
        for(size_t i=0;i<n;i++)out[i]=(uint8_t)P(in[i]);
        d=now()-t0;if(d<bd)bd=d;
    }
    printf("clz rule: mism %d/65536  true-count %d (expect 8192)  must-fail variant mism %d (expect >0)  ratio %.3fx copy  %s\n",
           mism,count,mism_wrong,bd/bc,(bd/bc)<1.3?"COPY-CLASS":"SLOW");
    return 0;
}
