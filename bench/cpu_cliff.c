// cpu_cliff.c — does the CPU's 60.75x DRAM->L1 latency ratio become throughput?
//
// The price list (notes/PREDICTIVE_LAW.md) says the biggest single win on this machine is
// CPU DRAM -> L1 at 60.75x, measured as LATENCY by the pointer-chase ladder. Every result in
// this repo so far was measured on the GPU, where the ceiling is 14.98x.
//
// This asks the question the ladder cannot: when you saturate the CPU with independent
// gathers (ILP), does the 60.75x survive, or does out-of-order overlap eat it?
//
// Table sizes chosen against this box's actual cache sizes:
//   32 KiB  < L1d 40 KiB      -> L1 resident
//   1 MiB   < L2 1.25 MiB     -> L2 resident
//   8 MiB   < L3 12 MiB       -> L3 resident
//   64 MiB  > L3              -> DRAM
//
// Bug #15 guard: one persistent parallel region, threads never re-fork.
// Bug #13 guard: every size is warmed before any size is timed.

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <time.h>
#include <omp.h>

static uint64_t now_ns(void){
    struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec*1000000000ull + (uint64_t)ts.tv_nsec;
}

static inline uint32_t xs(uint32_t *s){ *s ^= *s<<13; *s ^= *s>>17; *s ^= *s<<5; return *s; }

// 4 independent index chains so the OOO engine has misses to overlap.
// This is the difference between measuring latency (1 chain) and throughput (4 chains).
#define CHAINS 4

static double run(const uint32_t *tab, size_t entries, size_t n_per_thread, int T, uint64_t *sink)
{
    uint64_t acc = 0;
    double t0 = 0, t1 = 0;
    #pragma omp parallel reduction(+:acc) num_threads(T)
    {
        int tid = omp_get_thread_num();
        uint32_t s = 0x9e3779b9u ^ (uint32_t)(tid*2654435761u);
        if(s==0) s=1;
        uint32_t idx[CHAINS];
        for(int c=0;c<CHAINS;c++) idx[c] = xs(&s) % entries;

        #pragma omp barrier
        #pragma omp single
        t0 = (double)now_ns();

        for(size_t i=0;i<n_per_thread;i++){
            #pragma GCC unroll 4
            for(int c=0;c<CHAINS;c++){
                uint32_t v = tab[idx[c]];
                acc += v;
                idx[c] = (v ^ xs(&s)) % entries;
            }
        }

        #pragma omp barrier
        #pragma omp single
        t1 = (double)now_ns();
    }
    *sink = acc;
    return t1 - t0;
}

int main(int argc, char**argv)
{
    if(argc<3){ fprintf(stderr,"usage: %s <table_bytes> <gathers_per_thread> [threads]\n",argv[0]); return 2; }
    size_t bytes   = (size_t)atol(argv[1]);
    size_t npt     = (size_t)atol(argv[2]);
    int T          = (argc>3) ? atoi(argv[3]) : omp_get_max_threads();
    size_t entries = bytes/4;
    if(entries < 1024) entries = 1024;
    bytes = entries*4;

    uint32_t *tab = aligned_alloc(64, bytes);
    if(!tab){ fprintf(stderr,"alloc failed\n"); return 1; }
    uint32_t s = 12345;
    for(size_t i=0;i<entries;i++) tab[i] = xs(&s) % entries;   // values are also valid indices

    uint64_t sink=0;
    // warm (bug #13): touch the whole table and run the kernel once before timing
    volatile uint64_t w=0; for(size_t i=0;i<entries;i++) w += tab[i];
    run(tab, entries, npt/8 + 1, T, &sink);

    double best_ns = 1e30;
    for(int rep=0; rep<5; rep++){
        double ns = run(tab, entries, npt, T, &sink);
        if(ns < best_ns) best_ns = ns;
    }
    double total = (double)npt * (double)T * CHAINS;
    double ns_per = best_ns / total;
    double gs = total / best_ns;          // gathers per ns = G/s

    printf("table %8zu B (%7zu entries)  %2d thr  %8.2f ns/gather  %8.2f Ggather/s  sink=%llu\n",
           bytes, entries, T, ns_per, gs, (unsigned long long)(sink&0xffff));
    return 0;
}
