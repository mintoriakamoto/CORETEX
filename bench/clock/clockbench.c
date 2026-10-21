#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <omp.h>
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec+t.tv_nsec*1e-9;}
int main(){
    const uint64_t N=1ull<<31; volatile uint64_t sink=0;
    double t0=now(); uint64_t acc=0;
    #pragma omp parallel reduction(+:acc)
    { uint64_t x=(uint64_t)omp_get_thread_num()+1;
      for(uint64_t i=0;i<N/omp_get_num_threads();i++){x=x*6364136223846793005ull+1442695040888963407ull;acc+=x>>60;} }
    sink=acc; double d=now()-t0;
    printf("threads=%d  ops/s=%.3e  time=%.3f\n",omp_get_max_threads(),(double)N/d,d);
    return 0;
}
