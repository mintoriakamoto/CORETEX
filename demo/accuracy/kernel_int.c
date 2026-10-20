/*
 * Integer decision kernel for the CORETEX-style rule exported by accuracy.py.
 *   Z = B + A1*code1 + A2*code2   (codes are 0..127 uint8),   approve iff Z > 0
 *
 * Build:  gcc -O3 -march=native -fopenmp -o kernel_int kernel_int.c
 * Run:    ./kernel_int rule_k2_bc.txt [rows=100000000]
 *
 * Correctness checks (each can fail; the program exits 1 on failure):
 *   (a) scalar reference bitmap over all rows vs the bitmap written by the AVX-512 kernel (memcmp)
 *   (b) first N rows of the reference bitmap vs the decisions computed by numpy (read from the file)
 *   (c) popcount of the reference bitmap vs the expected positive count computed by numpy
 *   (d) every timed run's bitmap is re-compared with the reference after timing
 * Timing: best-of-7, median and worst reported (spread), per thread count.
 * Output is 1 bit per decision (packed); the timed loop writes it.
 */
#include <immintrin.h>
#include <omp.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static double now(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec * 1e-9;
}

static int cmp_d(const void *a, const void *b) {
    double x = *(const double *)a, y = *(const double *)b;
    return (x > y) - (x < y);
}

static void fail(const char *msg) {
    fprintf(stderr, "FAIL: %s\n", msg);
    exit(1);
}

/* AVX-512BW kernel: 32 decisions per int16 vector, 1 bit per decision out. */
static void kernel_avx512(const uint8_t *T, const uint8_t *R, uint8_t *bits,
                          int64_t rows, int16_t B, int16_t A1, int16_t A2) {
    const __m512i vb = _mm512_set1_epi16(B);
    const __m512i va1 = _mm512_set1_epi16(A1);
    const __m512i va2 = _mm512_set1_epi16(A2);
    const __m512i vz = _mm512_setzero_si512();
    const int64_t CH = 1 << 16; /* rows per work chunk, multiple of 32 */
    int64_t nch = (rows + CH - 1) / CH;
#pragma omp parallel for schedule(static)
    for (int64_t c = 0; c < nch; c++) {
        int64_t lo = c * CH, hi = lo + CH;
        if (hi > rows) hi = rows;
        for (int64_t i = lo; i < hi; i += 32) {
            __m512i t = _mm512_cvtepu8_epi16(_mm256_loadu_si256((const __m256i *)(T + i)));
            __m512i r = _mm512_cvtepu8_epi16(_mm256_loadu_si256((const __m256i *)(R + i)));
            __m512i z = _mm512_add_epi16(vb, _mm512_add_epi16(_mm512_mullo_epi16(va1, t),
                                                              _mm512_mullo_epi16(va2, r)));
            __mmask32 m = _mm512_cmpgt_epi16_mask(z, vz);
            uint32_t w = (uint32_t)m; /* bit j = row i+j; i is a multiple of 32 */
            memcpy(bits + (i >> 3), &w, 4);
        }
    }
}

static void kernel_copy(const uint8_t *src, uint8_t *dst, int64_t n) {
    const int64_t CH = 1 << 16;
    int64_t nch = (n + CH - 1) / CH;
#pragma omp parallel for schedule(static)
    for (int64_t c = 0; c < nch; c++) {
        int64_t lo = c * CH, hi = lo + CH;
        if (hi > n) hi = n;
        memcpy(dst + lo, src + lo, (size_t)(hi - lo));
    }
}

int main(int argc, char **argv) {
    if (argc < 2) fail("usage: kernel_int rule.txt [rows]");
    int64_t rows = argc > 2 ? atoll(argv[2]) : 100000000LL;
    if (rows % 64) fail("rows must be a multiple of 64");

    FILE *f = fopen(argv[1], "r");
    if (!f) fail("cannot open rule file");
    int k;
    long B;
    long A[3] = {0, 0, 0};
    if (fscanf(f, "%d %ld %ld %ld", &k, &B, &A[0], &A[1]) != 4) fail("bad header");
    if (k != 2) fail("this kernel implements k=2 only");
    int N;
    if (fscanf(f, "%d", &N) != 1 || N <= 0) fail("bad N");
    uint8_t *tc = malloc(N), *rc = malloc(N), *dn = malloc(N);
    for (int i = 0; i < N; i++) {
        int t, r, d;
        if (fscanf(f, "%d %d %d", &t, &r, &d) != 3) fail("bad test row");
        tc[i] = (uint8_t)t; rc[i] = (uint8_t)r; dn[i] = (uint8_t)d;
    }
    long long total_file, expected_pos;
    if (fscanf(f, "%lld %lld", &total_file, &expected_pos) != 2) fail("bad footer");
    fclose(f);
    if (total_file != rows) fail("rows argument does not match rule file tile total");

    /* int16 lanes need |B| + 127*(|A1|+|A2|) < 32767 */
    long bound = labs(B) + 127L * (labs(A[0]) + labs(A[1]));
    if (bound >= 32767) fail("int16 lane overflow for these coefficients");

    /* tile the N test rows to `rows` rows (row i uses test row i % N) */
    uint8_t *T = malloc(rows), *R = malloc(rows);
    if (!T || !R) fail("out of memory");
    for (int64_t i = 0, j = 0; i < rows; i++) {
        T[i] = tc[j]; R[i] = rc[j];
        if (++j == N) j = 0;
    }

    /* (a,b,c) scalar reference bitmap, integer arithmetic in int32 */
    uint8_t *ref = calloc(rows / 8, 1);
    for (int64_t i = 0; i < rows; i++) {
        int32_t z = (int32_t)B + (int32_t)A[0] * T[i] + (int32_t)A[1] * R[i];
        if (z > 0) ref[i >> 3] |= (uint8_t)(1u << (i & 7));
    }
    for (int i = 0; i < N; i++) {
        int bit = (ref[i >> 3] >> (i & 7)) & 1;
        if (bit != dn[i]) {
            fprintf(stderr, "row %d: C=%d numpy=%d\n", i, bit, dn[i]);
            fail("(b) scalar C decisions differ from numpy decisions on test rows");
        }
    }
    long long pc = 0;
    for (int64_t i = 0; i < rows / 8; i++) pc += __builtin_popcount(ref[i]);
    if (pc != expected_pos) {
        fprintf(stderr, "popcount %lld expected %lld\n", pc, expected_pos);
        fail("(c) positive count differs from numpy expectation");
    }
    printf("rule: Z = %ld + %ld*t + %ld*r  (approve iff Z>0), N=%d test rows, rows=%lld\n",
           B, A[0], A[1], N, (long long)rows);
    printf("correctness: scalar C == numpy on %d test rows; positives over %lld rows = %lld (numpy %lld)\n",
           N, (long long)rows, pc, expected_pos);

    uint8_t *out = aligned_alloc(64, rows / 8);
    uint8_t *cpy = aligned_alloc(64, rows);
    if (!out || !cpy) fail("out of memory (out/cpy)");
    const int REPS = 7;
    int thread_cfg[2] = {1, 4};
    for (int ti = 0; ti < 2; ti++) {
        int nt = thread_cfg[ti];
        omp_set_num_threads(nt);
        double tt[REPS];
        for (int rep = 0; rep < REPS; rep++) {
            memset(out, 0, rows / 8);
            double t0 = now();
            kernel_avx512(T, R, out, rows, (int16_t)B, (int16_t)A[0], (int16_t)A[1]);
            tt[rep] = now() - t0;
            /* (d) every timed run is compared against the scalar reference */
            if (memcmp(out, ref, rows / 8) != 0) fail("(a) AVX-512 bitmap differs from scalar reference");
        }
        qsort(tt, REPS, sizeof(double), cmp_d);
        printf("avx512 threads=%d  best %.4g dec/s  median %.4g  worst %.4g  (best %.4f s, worst %.4f s)  "
               "bitmap == reference: OK\n",
               nt, rows / tt[0], rows / tt[REPS / 2], rows / tt[REPS - 1], tt[0], tt[REPS - 1]);
    }
    /* copy baseline: same rows, 1 byte/row written (not a decision output format; reference point only) */
    for (int ti = 0; ti < 2; ti++) {
        int nt = thread_cfg[ti];
        omp_set_num_threads(nt);
        double tt[REPS];
        for (int rep = 0; rep < REPS; rep++) {
            double t0 = now();
            kernel_copy(T, cpy, rows);
            tt[rep] = now() - t0;
        }
        qsort(tt, REPS, sizeof(double), cmp_d);
        printf("copy-1B/row threads=%d  best %.4g rows/s  median %.4g  worst %.4g\n",
               nt, rows / tt[0], rows / tt[REPS / 2], rows / tt[REPS - 1]);
    }
    if (memcmp(cpy, T, rows) != 0) fail("copy baseline corrupted");
    return 0;
}
