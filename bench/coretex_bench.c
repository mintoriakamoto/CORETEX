// CORETEX reference benchmark: is an integer decision more expensive than a copy?
// Build: gcc -O3 -march=native -fopenmp coretex_bench.c -o coretex_bench
// Run:   ./coretex_bench [rows_log2=28] [reps=7]
#include <omp.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

// Linear score z = -1143 + 40*trust - 32*risk (shape from the project notes);
// LO/HI cutpoints are illustrative.
#define LO (-2000)
#define HI 2000

static inline uint8_t decide(uint8_t t, uint8_t r) {
    int z = -1143 + 40 * (int)t - 32 * (int)r;
    return z >= HI ? 0 : (z <= LO ? 1 : 2);  // 0 approve, 1 deny, 2 escalate
}

static uint8_t lut[1 << 14];  // 2^16 states x 2 bits = 16 KB

static uint8_t lut8[1 << 16];  // 1 byte per state = 64 KB

static inline uint8_t lut_get(uint8_t t, uint8_t r) {
    uint32_t idx = ((uint32_t)t << 8) | r;
    return (lut[idx >> 2] >> ((idx & 3) * 2)) & 3;
}

static double now(void) { return omp_get_wtime(); }

typedef struct { const char *name; double best; double bytes_per_row; uint64_t check; } result;

int main(int argc, char **argv) {
    int lg = argc > 1 ? atoi(argv[1]) : 28;
    int reps = argc > 2 ? atoi(argv[2]) : 7;
    size_t n = (size_t)1 << lg;

    for (uint32_t s = 0; s < 65536; s++) {
        uint8_t v = decide(s >> 8, s & 255);
        lut[s >> 2] |= v << ((s & 3) * 2);
        lut8[s] = v;
    }
    size_t mism = 0;
    for (uint32_t s = 0; s < 65536; s++)
        if (lut_get(s >> 8, s & 255) != decide(s >> 8, s & 255) || lut8[s] != decide(s >> 8, s & 255)) mism++;

    uint8_t *t = aligned_alloc(64, n), *r = aligned_alloc(64, n), *out = aligned_alloc(64, n);
    if (!t || !r || !out) { fprintf(stderr, "alloc failed\n"); return 1; }
#pragma omp parallel for schedule(static)
    for (size_t i = 0; i < n; i++) {
        uint64_t x = (i + 1) * 0x9E3779B97F4A7C15ull;
        x ^= x >> 29; x *= 0xBF58476D1CE4E5B9ull; x ^= x >> 32;
        t[i] = (uint8_t)x; r[i] = (uint8_t)(x >> 8); out[i] = 0;
    }

    result res[7] = {
        {"read   (2 B/row)", 1e30, 2, 0}, {"copy   (3 B/row)", 1e30, 3, 0},
        {"decide (3 B/row)", 1e30, 3, 0}, {"count  (2 B/row)", 1e30, 2, 0},
        {"lut2b  (3 B/row)", 1e30, 3, 0}, {"lut2bc (2 B/row)", 1e30, 2, 0},
        {"lut8   (3 B/row)", 1e30, 3, 0},
    };

    for (int rep = 0; rep < reps + 1; rep++) {
        for (int k = 0; k < 7; k++) {
            uint64_t acc = 0;
            double t0 = now();
            switch (k) {
            case 0:
#pragma omp parallel for reduction(+:acc) schedule(static)
                for (size_t i = 0; i < n; i++) acc += t[i] + r[i];
                break;
            case 1:
#pragma omp parallel for schedule(static)
                for (size_t i = 0; i < n; i++) out[i] = t[i] ^ r[i];
                break;
            case 2:
#pragma omp parallel for schedule(static)
                for (size_t i = 0; i < n; i++) out[i] = decide(t[i], r[i]);
                break;
            case 3:
#pragma omp parallel for reduction(+:acc) schedule(static)
                for (size_t i = 0; i < n; i++) acc += decide(t[i], r[i]) == 0;
                break;
            case 4:
#pragma omp parallel for schedule(static)
                for (size_t i = 0; i < n; i++) out[i] = lut_get(t[i], r[i]);
                break;
            case 5:
#pragma omp parallel for reduction(+:acc) schedule(static)
                for (size_t i = 0; i < n; i++) acc += lut_get(t[i], r[i]) == 0;
                break;
            case 6:
#pragma omp parallel for schedule(static)
                for (size_t i = 0; i < n; i++) out[i] = lut8[((uint32_t)t[i] << 8) | r[i]];
                break;
            }
            double dt = now() - t0;
            if (k == 1 || k == 2 || k == 4 || k == 6) {
                uint64_t s = 0;
                for (size_t i = 0; i < n; i += 4099) s += out[i];
                acc = s;
            }
            if (rep > 0 && dt < res[k].best) res[k].best = dt;  // rep 0 is warm-up
            res[k].check = acc;
        }
    }

    size_t out_mism = 0;
    for (size_t i = 0; i < n; i += 997) if (out[i] != decide(t[i], r[i])) out_mism++;

    printf("threads=%d rows=2^%d (%zu) reps=%d\n", omp_get_max_threads(), lg, n, reps);
    printf("state check: %zu / 65536 LUT-vs-arithmetic mismatches\n", mism);
    printf("output check: %zu mismatches in sampled lut output\n", out_mism);
    printf("approve count: decide=%llu lut=%llu\n\n",
           (unsigned long long)res[3].check, (unsigned long long)res[5].check);
    printf("%-18s %14s %10s\n", "kernel", "decisions/s", "GB/s");
    for (int k = 0; k < 7; k++)
        printf("%-18s %14.3e %10.2f\n", res[k].name, n / res[k].best,
               n * res[k].bytes_per_row / res[k].best / 1e9);
    printf("\narithmetic cost (copy -> decide): %.2fx\n", res[2].best / res[1].best);
    printf("output removal  (decide -> count): %.2fx faster\n", res[2].best / res[3].best);
    printf("2-bit table vs arithmetic (lut2b / decide): %.2fx time\n", res[4].best / res[2].best);
    printf("byte table vs arithmetic  (lut8 / decide):  %.2fx time\n", res[6].best / res[2].best);
    return mism || out_mism || res[3].check != res[5].check;
}
