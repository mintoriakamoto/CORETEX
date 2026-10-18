// CORETEX frontier experiments: packed output, 256-lane consensus.
// Build: gcc -O3 -march=native -fopenmp frontier.c -o frontier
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
static double now(void) { return omp_get_wtime(); }

static void exp_packed_output(void) {
    size_t n = (size_t)1 << 28;
    uint8_t *t = aligned_alloc(64, n), *r = aligned_alloc(64, n);
    uint8_t *o8 = aligned_alloc(64, n), *o2 = aligned_alloc(64, n / 4);
#pragma omp parallel for
    for (size_t i = 0; i < n; i++) {
        uint64_t x = (i + 1) * 0x9E3779B97F4A7C15ull;
        x ^= x >> 31; t[i] = (uint8_t)x; r[i] = (uint8_t)(x >> 8); o8[i] = 0;
    }
#pragma omp parallel for
    for (size_t i = 0; i < n / 4; i++) o2[i] = 0;

    double best[3] = {1e30, 1e30, 1e30};
    uint64_t cnt = 0;
    for (int rep = 0; rep <= 5; rep++) {
        double t0 = now();
#pragma omp parallel for
        for (size_t i = 0; i < n; i++) o8[i] = decide(t[i], r[i]);
        double d0 = now() - t0;

        t0 = now();
#pragma omp parallel for
        for (size_t j = 0; j < n / 4; j++) {
            size_t i = 4 * j;
            o2[j] = (uint8_t)(decide(t[i], r[i]) | decide(t[i + 1], r[i + 1]) << 2 |
                              decide(t[i + 2], r[i + 2]) << 4 | decide(t[i + 3], r[i + 3]) << 6);
        }
        double d1 = now() - t0;

        uint64_t c = 0;
        t0 = now();
#pragma omp parallel for reduction(+:c)
        for (size_t i = 0; i < n; i++) c += decide(t[i], r[i]) == 0;
        double d2 = now() - t0;
        cnt = c;

        if (rep) {
            if (d0 < best[0]) best[0] = d0;
            if (d1 < best[1]) best[1] = d1;
            if (d2 < best[2]) best[2] = d2;
        }
    }
    size_t bad = 0;
    for (size_t i = 0; i < n; i += 1009)
        if (((o2[i / 4] >> ((i & 3) * 2)) & 3) != o8[i]) bad++;
    printf("[E1] output packing, 2^28 rows, approve=%llu, packed-vs-u8 mismatches=%zu\n",
           (unsigned long long)cnt, bad);
    printf("     u8 out (3.00 B/row): %.3e dec/s\n", n / best[0]);
    printf("     2-bit  (2.25 B/row): %.3e dec/s  %.2fx vs u8\n", n / best[1], best[0] / best[1]);
    printf("     count  (2.00 B/row): %.3e dec/s  %.2fx vs u8\n", n / best[2], best[0] / best[2]);
    free(t); free(r); free(o8); free(o2);
}

// 256 lanes x 2 bits per 64-byte word. 00 approve, 01 deny, 10 escalate.
static inline void word_stats(const uint64_t *w, uint64_t *approve, uint64_t *deny) {
    const uint64_t m = 0x5555555555555555ull;
    for (int k = 0; k < 8; k++) {
        uint64_t lo = w[k] & m, hi = (w[k] >> 1) & m;
        *approve += (uint64_t)__builtin_popcountll(~(lo | hi) & m);
        *deny += (uint64_t)__builtin_popcountll(lo & ~hi);
    }
}

static void run_consensus(const char *label, const uint64_t *w, size_t words, int passes) {
    double best = 1e30;
    uint64_t a = 0, d = 0;
    for (int rep = 0; rep <= 5; rep++) {
        uint64_t sa = 0, sd = 0;
        double t0 = now();
#pragma omp parallel for reduction(+:sa, sd) collapse(2)
        for (int p = 0; p < passes; p++)
            for (size_t i = 0; i < words; i++) word_stats(w + 8 * i, &sa, &sd);
        double dt = now() - t0;
        if (rep && dt < best) best = dt;
        a = sa; d = sd;
    }
    double total = (double)words * passes;
    printf("     %-26s %.3e words/s = %.3e lane-verdicts/s (approve=%llu deny=%llu)\n",
           label, total / best, total * 256 / best, (unsigned long long)a, (unsigned long long)d);
}

static void exp_consensus(void) {
    size_t big = (size_t)1 << 22;  // 4M words = 256 MB, streamed from DRAM
    uint64_t *w = aligned_alloc(64, big * 64);
#pragma omp parallel for
    for (size_t i = 0; i < big * 8; i++) {
        uint64_t x = (i + 7) * 0xD1B54A32D192ED03ull;
        x ^= x >> 29;
        w[i] = x & ~((x >> 1) & x & 0x5555555555555555ull);  // keep lanes in {00,01,10}
    }
    printf("[E2] 256-lane consensus words (popcount of approve and deny lanes)\n");
    run_consensus("DRAM-streamed (256 MB):", w, big, 1);
    run_consensus("cache-resident (4 KB):", w, 64, 1 << 16);
    free(w);
}

int main(void) {
    printf("threads=%d\n", omp_get_max_threads());
    exp_packed_output();
    exp_consensus();
    return 0;
}
