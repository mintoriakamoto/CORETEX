#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <omp.h>
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec+t.tv_nsec*1e-9;}
static uint8_t T[128];
#define RUN(NAME,REF,EXPR) do{ \
  int mism=0; for(uint32_t s=0;s<65536;s++){int t=s&127,r=(s>>7)&127;(void)t;(void)r; \
    int ref=(REF); int got; {uint16_t S=(uint16_t)s;int t2=S&127,r2=(S>>7)&127;(void)t2;(void)r2;got=(EXPR);} mism+=got!=ref;} \
  double bc=1e9,bd=1e9; \
  for(int k=0;k<reps;k++){double t0=now(); \
    _Pragma("omp parallel for schedule(static)") for(size_t i=0;i<n;i++)out[i]=(uint8_t)in[i]; \
    double d=now()-t0;if(d<bc)bc=d; t0=now(); \
    _Pragma("omp parallel for schedule(static)") for(size_t i=0;i<n;i++){uint16_t S=in[i];int t2=S&127,r2=(S>>7)&127;(void)t2;(void)r2;out[i]=(uint8_t)(EXPR);} \
    d=now()-t0;if(d<bd)bd=d;} \
  printf("%s  mism %d/65536  ratio %.3fx copy  %s\n",NAME,mism,bd/bc, (bd/bc)<1.3?"COPY-CLASS":"SLOW"); }while(0)
int main(int argc,char**argv){
    size_t n=(size_t)1<<(argc>1?atoi(argv[1]):28);int reps=argc>2?atoi(argv[2]):5;
    uint16_t*in=aligned_alloc(64,n*2);uint8_t*out=aligned_alloc(64,n);
    uint64_t x=88172645463325252ull;for(size_t i=0;i<n;i++){x^=x<<13;x^=x>>7;x^=x<<17;in[i]=(uint16_t)x;}
    for(int i=0;i<128;i++)T[i]=(uint8_t)((i*37+11)&0xff);
    printf("threads=%d n=%zu\n",omp_get_max_threads(),n);
    #define REF_A (((t^r^(t>>1))&1)==0)
    #define EXPR_A (((t2^r2^(t2>>1))&1)==0)
    RUN("A",REF_A,(((t2^r2^(t2>>1))&1)==0));
    #define REF_B ((t*r)%7==3)
    #define EXPR_B ((t2*r2)%7==3)
    RUN("B",REF_B,((t2*r2)%7==3));
    #define REF_C ((T[t]&1)==0)
    #define EXPR_C ((T[t2]&1)==0)
    RUN("C",REF_C,((T[t2]&1)==0));
    #define REF_D (((t<r)?t:r)>=40 && ((t>r)?t:r)<=100)
    #define EXPR_D ((((t2<r2)?t2:r2)>=40) && (((t2>r2)?t2:r2)<=100))
    RUN("D",REF_D,((((t2<r2)?t2:r2)>=40)&&(((t2>r2)?t2:r2)<=100)));
    #define REF_E (__builtin_clz((unsigned)(t|r)|0x10000u)-15>=3)
    #define EXPR_E (__builtin_clz((unsigned)(t2|r2)|0x10000u)-15>=3)
    RUN("E",REF_E,(__builtin_clz((unsigned)(t2|r2)|0x10000u)-15>=3));
    return 0;
}
