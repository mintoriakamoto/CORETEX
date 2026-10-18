// Per-call latency of the decision kernel vs batch size: one thread vs an OpenMP region per call.
// Build: gcc -O3 -march=native -fopenmp small_batch.c -o small_batch
#include <omp.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#define LO (-2000)
#define HI 2000
static inline uint8_t decide(uint8_t t, uint8_t r) {
    int z = -1143 + 40 * (int)t - 32 * (int)r;
    return z >= HI ? 0 : (z <= LO ? 1 : 2);
}

int main(void) {
    size_t maxn = (size_t)1 << 22;
    uint8_t *t = malloc(maxn), *r = malloc(maxn), *o = malloc(maxn);
    for (size_t i = 0; i < maxn; i++) { uint64_t x = (i + 1) * 0x9E3779B97F4A7C15ull; x ^= x >> 31; t[i] = x; r[i] = x >> 8; }
    size_t sizes[] = {1, 16, 256, 1000, 4096, 16000, 65536, 262144, 1048576, 4194304};
    printf("threads=%d\n%10s %16s %16s %10s\n", omp_get_max_threads(), "N", "1 thread (ns)", "omp region (ns)", "winner");
    for (size_t k = 0; k < sizeof sizes / sizeof *sizes; k++) {
        size_t n = sizes[k];
        int iters = (int)(20000000 / (n + 64)) + 3;
        double b1 = 1e30, bp = 1e30;
        for (int rep = 0; rep < 5; rep++) {
            double t0 = omp_get_wtime();
            for (int it = 0; it < iters; it++) {
                for (size_t i = 0; i < n; i++) o[i] = decide(t[i], r[i]);
                __asm__ volatile("" ::"r"(o) : "memory");
            }
            double d1 = (omp_get_wtime() - t0) / iters;
            t0 = omp_get_wtime();
            for (int it = 0; it < iters; it++) {
#pragma omp parallel for schedule(static)
                for (size_t i = 0; i < n; i++) o[i] = decide(t[i], r[i]);
                __asm__ volatile("" ::"r"(o) : "memory");
            }
            double dp = (omp_get_wtime() - t0) / iters;
            if (d1 < b1) b1 = d1;
            if (dp < bp) bp = dp;
        }
        printf("%10zu %16.1f %16.1f %10s\n", n, b1 * 1e9, bp * 1e9, b1 <= bp ? "1 thread" : "parallel");
    }
    return 0;
}
