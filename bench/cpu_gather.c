#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <time.h>
#include <omp.h>
#define TBL 32768
static inline uint64_t ns(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);
  return (uint64_t)t.tv_sec*1000000000ull+t.tv_nsec;}
int main(int argc,char**argv){
  long N = atol(argv[1]);
  uint8_t* t=(uint8_t*)malloc(TBL); for(int i=0;i<TBL;i++) t[i]=(uint8_t)(i*7);
  uint32_t* in=(uint32_t*)malloc((size_t)N*4); srand(5);
  for(long i=0;i<N;i++) in[i]=(uint32_t)(rand()%TBL);
  uint8_t* out=(uint8_t*)malloc(N);
  double best=1e30; int nthr=0;
  // PERSISTENT parallel region: one fork/join for all reps, not one per rep.
  #pragma omp parallel
  {
    int tid=omp_get_thread_num(), nt=omp_get_num_threads();
    if(tid==0) nthr=nt;
    for(int r=0;r<6;r++){
      #pragma omp barrier
      uint64_t a=ns();
      for(long i=tid;i<N;i+=nt) out[i]=t[in[i]];
      uint64_t b=ns();
      #pragma omp barrier
      if(tid==0 && r>0){ double v=(double)(b-a); if(v<best) best=v; }
    }
  }
  printf("CPU %ld (%d thr): %.2f Ggather/s (%.1f ns total)\n",
         N, nthr, (double)N/best*1e9/1e9, best);
  return 0;
}
