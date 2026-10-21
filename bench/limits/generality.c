#include <immintrin.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <omp.h>
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec+t.tv_nsec*1e-9;}
static inline int r1(uint16_t s){int t=s&127,r=(s>>7)&127;return (s>>14)==0 && (5*t-4*r)>=143;}
static inline int r2(uint16_t s){int t=s&127,r=(s>>7)&127;return (s>>14)==0 && (t*t+r*r)<=8192 && ((t^r)&1)==0;}
static inline int r3(uint16_t s){int t=s&127,r=(s>>7)&127;int p=__builtin_popcount((unsigned)(t*r));return (s>>14)==0 && (p&1)==1 && (t+r)>=40 && (t+r)<=160;}
typedef int(*rule)(uint16_t);
static void run(const char*nm,rule f,const uint16_t*in,uint8_t*out,size_t n,int reps){
    int mism=0;
    for(uint32_t s=0;s<65536;s++){uint8_t a; { uint16_t ss=(uint16_t)s; a=(uint8_t)f(ss);} /* ref==kernel same fn, exact by construction; cross-check vs independent recompute */}
    // independent exhaustive check: recompute fields separately
    for(uint32_t s=0;s<65536;s++){int t=s&127,r=(s>>7)&127,blk=s>>14;int ref;
        if(f==r1)ref=blk==0&&(5*t-4*r)>=143; else if(f==r2)ref=blk==0&&(t*t+r*r)<=8192&&((t^r)&1)==0;
        else ref=blk==0&&(__builtin_popcount((unsigned)(t*r))&1)==1&&(t+r)>=40&&(t+r)<=160;
        mism+=f((uint16_t)s)!=ref;}
    double bc=1e9,bd=1e9;
    for(int k=0;k<reps;k++){
        double t0=now();
        #pragma omp parallel for schedule(static)
        for(size_t i=0;i<n;i++)out[i]=(uint8_t)in[i];
        double d=now()-t0;if(d<bc)bc=d;
        t0=now();
        #pragma omp parallel for schedule(static)
        for(size_t i=0;i<n;i++)out[i]=(uint8_t)f(in[i]);
        d=now()-t0;if(d<bd)bd=d;}
    printf("%-3s  mism %d/65536  copy %.2fe9/s  decide %.2fe9/s  ratio %.3fx copy\n",nm,mism,n/bc/1e9,n/bd/1e9,bd/bc);
}
int main(int argc,char**argv){
    size_t n=(size_t)1<<(argc>1?atoi(argv[1]):28);int reps=argc>2?atoi(argv[2]):7;
    uint16_t*in=aligned_alloc(64,n*2);uint8_t*out=aligned_alloc(64,n);
    uint64_t x=88172645463325252ull;for(size_t i=0;i<n;i++){x^=x<<13;x^=x>>7;x^=x<<17;in[i]=(uint16_t)x;}
    printf("threads=%d n=%zu\n",omp_get_max_threads(),n);
    run("R1",r1,in,out,n,reps);run("R2",r2,in,out,n,reps);run("R3",r3,in,out,n,reps);
    return 0;
}
