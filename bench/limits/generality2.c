#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <omp.h>
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec+t.tv_nsec*1e-9;}
#define BENCH(NAME,EXPR) do{ \
  int mism=0; for(uint32_t s=0;s<65536;s++){int t=s&127,r=(s>>7)&127,blk=s>>14;(void)blk;int ref=(REF);int got;{uint16_t S=(uint16_t)s;int t2=S&127,r2=(S>>7)&127,blk2=S>>14;(void)blk2;got=(EXPR_S);}mism+=got!=ref;} \
  double bc=1e9,bd=1e9; \
  for(int k=0;k<reps;k++){double t0=now(); \
    _Pragma("omp parallel for schedule(static)") for(size_t i=0;i<n;i++)out[i]=(uint8_t)in[i]; \
    double d=now()-t0;if(d<bc)bc=d; t0=now(); \
    _Pragma("omp parallel for schedule(static)") for(size_t i=0;i<n;i++){uint16_t S=in[i];int t2=S&127,r2=(S>>7)&127,blk2=S>>14;(void)blk2;out[i]=(uint8_t)(EXPR_S);} \
    d=now()-t0;if(d<bd)bd=d;} \
  printf("%-3s  mism %d/65536  copy %.2fe9/s  decide %.2fe9/s  ratio %.3fx copy\n",NAME,mism,n/bc/1e9,n/bd/1e9,bd/bc);}while(0)
int main(int argc,char**argv){
    size_t n=(size_t)1<<(argc>1?atoi(argv[1]):28);int reps=argc>2?atoi(argv[2]):7;
    uint16_t*in=aligned_alloc(64,n*2);uint8_t*out=aligned_alloc(64,n);
    uint64_t x=88172645463325252ull;for(size_t i=0;i<n;i++){x^=x<<13;x^=x>>7;x^=x<<17;in[i]=(uint16_t)x;}
    printf("threads=%d n=%zu  (each rule inlined, auto-vectorizable)\n",omp_get_max_threads(),n);
    #define REF (blk==0&&(5*t-4*r)>=143)
    #define EXPR_S (blk2==0&&(5*t2-4*r2)>=143)
    BENCH("R1",0);
    #undef REF
    #undef EXPR_S
    #define REF (blk==0&&(t*t+r*r)<=8192&&((t^r)&1)==0)
    #define EXPR_S (blk2==0&&(t2*t2+r2*r2)<=8192&&((t2^r2)&1)==0)
    BENCH("R2",0);
    #undef REF
    #undef EXPR_S
    #define REF (blk==0&&(__builtin_popcount((unsigned)(t*r))&1)==1&&(t+r)>=40&&(t+r)<=160)
    #define EXPR_S (blk2==0&&(__builtin_popcount((unsigned)(t2*r2))&1)==1&&(t2+r2)>=40&&(t2+r2)<=160)
    BENCH("R3",0);
    return 0;
}
