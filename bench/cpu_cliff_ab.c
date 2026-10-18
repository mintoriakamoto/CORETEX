// cpu_cliff_ab.c — interleaved A/B so contention averages out of the ratio.
//
// The box is at load ~6 with a miner at 735% CPU. Sequential arms would compare two different
// amounts of contention. This alternates A and B inside one process, many rounds, and takes the
// MINIMUM of each: the least-contended sample wins, so the ratio is the ratio of the machine,
// not of the load.
//
// The question: the pointer-chase ladder measured CPU DRAM -> L1 as 60.75x LATENCY.
// Does that survive as THROUGHPUT when the out-of-order engine has independent misses to overlap?
// Chains is the ILP depth. Sweeping it shows how much of the latency ratio is real.

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <time.h>
#include <omp.h>

static uint64_t now_ns(void){
    struct timespec ts; clock_gettime(CLOCK_MONOTONIC,&ts);
    return (uint64_t)ts.tv_sec*1000000000ull+(uint64_t)ts.tv_nsec;
}
static inline uint32_t xs(uint32_t *s){ *s^=*s<<13; *s^=*s>>17; *s^=*s<<5; return *s; }

static double timed(const uint32_t *tab, size_t entries, size_t npt, int T, int CH, uint64_t *sink)
{
    uint64_t acc=0; double t0=0,t1=0;
    #pragma omp parallel reduction(+:acc) num_threads(T)
    {
        int tid=omp_get_thread_num();
        uint32_t s=0x9e3779b9u^(uint32_t)(tid*2654435761u); if(!s)s=1;
        uint32_t idx[16];
        for(int c=0;c<CH;c++) idx[c]=xs(&s)%entries;
        #pragma omp barrier
        #pragma omp single
        t0=(double)now_ns();
        for(size_t i=0;i<npt;i++){
            #pragma GCC unroll 4
            for(int c=0;c<CH;c++){
                uint32_t v=tab[idx[c]];
                acc+=v;
                idx[c]=(v^xs(&s))%entries;
            }
        }
        #pragma omp barrier
        #pragma omp single
        t1=(double)now_ns();
    }
    *sink=acc;
    return t1-t0;
}

int main(int argc,char**argv)
{
    size_t npt = (argc>1)?(size_t)atol(argv[1]):500000;
    int T      = (argc>2)?atoi(argv[2]):8;
    int rounds = (argc>3)?atoi(argv[3]):9;
    int chs[]  = {1,2,4,8,16};
    int nch    = 5;
    size_t sizes[] = {32*1024, 64*1024*1024};   // L1-resident vs DRAM
    const char *nm[] = {"L1  32KiB","DRAM 64MiB"};

    uint32_t *tab[2]; size_t ent[2];
    for(int k=0;k<2;k++){
        ent[k]=sizes[k]/4;
        tab[k]=aligned_alloc(64,sizes[k]);
        uint32_t s=999+k;
        for(size_t i=0;i<ent[k];i++) tab[k][i]=xs(&s)%ent[k];
    }

    printf("threads=%d  gathers/thread=%zu  rounds=%d  (min over rounds)\n\n",T,npt,rounds);
    printf("%-10s %10s %10s %12s %10s\n","chains","L1 ns/g","DRAM ns/g","DRAM/L1","G/s @DRAM");

    for(int ci=0;ci<nch;ci++){
        int CH = chs[ci];
        double best[2]={1e30,1e30};
        uint64_t sink;
        // warm both at this chain depth before timing anything (bug #13)
        for(int k=0;k<2;k++) timed(tab[k],ent[k],npt/4+1,T,CH,&sink);

        for(int r=0;r<rounds;r++){
            for(int k=0;k<2;k++){
                double ns=timed(tab[k],ent[k],npt,T,CH,&sink);
                double per=ns/((double)npt*T*CH);
                if(per<best[k]) best[k]=per;
            }
        }
        double gs_dram = 1.0/best[1];
        printf("%-10d %10.3f %10.3f %12.2fx %10.3f\n",CH,best[0],best[1],best[1]/best[0],gs_dram);
    }
    return 0;
}
