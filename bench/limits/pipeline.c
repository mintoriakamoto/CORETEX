// Whole-pipeline test, per PREREG_pipeline.md.
//   P0: producer stores 16-bit states; consumer = decide_packed (state in, byte out).
//   P1: producer stores L = 5t - 4r (flagged -> -32768); consumer = decide_precomp (L in, 1-bit out).
//   P2: fused; states made in registers, 1-bit mask out, nothing stored in between.
// Build: gcc -O3 -march=native -mprefer-vector-width=512 -fopenmp pipeline.c dec_packed.c dec_precomp.c -o pipeline
// Usage: ./pipeline [n_log2=28] [reps=7]   (run only when load average < 1.0)
#include <immintrin.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <omp.h>

void decide_packed(const uint16_t* restrict in, uint8_t* restrict out, size_t n);
void decide_precomp(const int16_t* restrict L, uint32_t* restrict out, size_t n);
int16_t encode_state(uint16_t s);

static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec * 1e-9; }

// The producer's source of states: a cheap integer hash of the row index, identical in every pipeline.
static inline uint16_t src(uint32_t i) { uint32_t x = i * 2654435761u; x ^= x >> 15; return (uint16_t)x; }
static inline int16_t enc(uint16_t s) {
    int t = s & 127, r = (s >> 7) & 127;
    return (s >> 14) ? INT16_MIN : (int16_t)(5 * t - 4 * r);
}

int main(int argc, char** argv) {
    size_t n = (size_t)1 << (argc > 1 ? atoi(argv[1]) : 28);
    int reps = argc > 2 ? atoi(argv[2]) : 7;
    uint16_t* s = aligned_alloc(64, n * 2); int16_t* L = aligned_alloc(64, n * 2);
    uint8_t* ob = aligned_alloc(64, n);
    uint32_t* m1 = aligned_alloc(64, n / 8); uint32_t* m2 = aligned_alloc(64, n / 8);
    long nb = (long)(n / 32);
    double b0 = 1e9, b1 = 1e9, b2 = 1e9;
    for (int k = 0; k < reps; k++) {
        double t0 = now();
        #pragma omp parallel for schedule(static)
        for (long b = 0; b < nb; b++) for (int j = 0; j < 32; j++) s[b * 32 + j] = src((uint32_t)(b * 32 + j));
        #pragma omp parallel for schedule(static)
        for (long b = 0; b < nb; b += 2048) decide_packed(s + b * 32, ob + b * 32, (size_t)((b + 2048 <= nb ? 2048 : nb - b) * 32));
        double d = now() - t0; if (d < b0) b0 = d;

        t0 = now();
        #pragma omp parallel for schedule(static)
        for (long b = 0; b < nb; b++) for (int j = 0; j < 32; j++) L[b * 32 + j] = enc(src((uint32_t)(b * 32 + j)));
        #pragma omp parallel for schedule(static)
        for (long b = 0; b < nb; b += 2048) decide_precomp(L + b * 32, m1 + b, (size_t)((b + 2048 <= nb ? 2048 : nb - b) * 32));
        d = now() - t0; if (d < b1) b1 = d;

        t0 = now();
        #ifndef FUSED_THR
#define FUSED_THR 143
#endif
        const __m512i thr = _mm512_set1_epi16(FUSED_THR);   // -DFUSED_THR=144 is the must-fail check
        #pragma omp parallel for schedule(static)
        for (long b = 0; b < nb; b++) {
            int16_t buf[32] __attribute__((aligned(64)));
            for (int j = 0; j < 32; j++) buf[j] = enc(src((uint32_t)(b * 32 + j)));
            m2[b] = (uint32_t)_mm512_cmpge_epi16_mask(_mm512_load_si512((const void*)buf), thr);
        }
        d = now() - t0; if (d < b2) b2 = d;
    }
    size_t bad1 = 0, bad2 = 0;   // every row of P1 and P2 must agree with P0
    for (size_t i = 0; i < n; i++) {
        bad1 += ob[i] != ((m1[i / 32] >> (i % 32)) & 1);
        bad2 += ob[i] != ((m2[i / 32] >> (i % 32)) & 1);
    }
    printf("threads=%d n=%zu\n", omp_get_max_threads(), n);
    printf("P0 stored-state  %.3f s  %.2fe9/s\n", b0, n / b0 / 1e9);
    printf("P1 precomputed   %.3f s  %.2fe9/s  P1/P0 time %.3f  disagreements %zu\n", b1, n / b1 / 1e9, b1 / b0, bad1);
    printf("P2 fused         %.3f s  %.2fe9/s  P2/P0 time %.3f  disagreements %zu\n", b2, n / b2 / 1e9, b2 / b0, bad2);
    return (bad1 || bad2) ? 1 : 0;
}
