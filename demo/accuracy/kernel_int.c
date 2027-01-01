/*
 * Integer decision kernel for the CORETEX-style rule exported by accuracy.py.
 *   Z = B + A1*code1 + A2*code2   (codes are 0..127 uint8),   approve iff Z > 0
 *
 * Build:  gcc -O3 -fopenmp -o kernel_int kernel_int.c
 * Run:    ./kernel_int rule_k2_bc.txt [rows=100000000]
 *
 * Optional CORETEX_KERNEL=auto calibrates vector paths for each thread count.
 * Set scalar, avx2, avx512 or maddubs to force a compatible implementation.
 * Compile without -march=native for a portable binary.
 *
 * Correctness checks (each can fail; the program exits 1 on failure):
 *   (a) scalar reference bitmap over all rows vs the bitmap written by the selected kernel (memcmp)
 *   (b) first N rows of the reference bitmap vs the decisions computed by numpy (read from the file)
 *   (c) popcount of the reference bitmap vs the expected positive count computed by numpy
 *   (d) every timed run's bitmap is re-compared with the reference after timing
 * Timing: best-of-7, median and worst reported (spread), per thread count.
 * Output is 1 bit per decision (packed); the timed loop writes it.
 */
#if (defined(__x86_64__) || defined(__i386__)) && defined(__GNUC__)
#define CORETEX_X86 1
#include <immintrin.h>
#else
#define CORETEX_X86 0
#endif
#include <ctype.h>
#include <errno.h>
#include <inttypes.h>
#include <limits.h>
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

typedef void (*kernel_fn)(const uint8_t *, const uint8_t *, uint8_t *,
                          int64_t, int16_t, int16_t, int16_t);
typedef struct {
    const char *name;
    kernel_fn run;
} kernel;

static void kernel_scalar(const uint8_t *T, const uint8_t *R, uint8_t *bits,
                          int64_t rows, int16_t B, int16_t A1, int16_t A2) {
#pragma omp parallel for schedule(static)
    for (int64_t i = 0; i < rows; i += 8) {
        unsigned m = 0;
        for (int j = 0; j < 8; j++)
            m |= (unsigned)(B + A1 * T[i+j] + A2 * R[i+j] > 0) << j;
        bits[i >> 3] = (uint8_t)m;
    }
}

#if CORETEX_X86
__attribute__((target("avx2")))
static void kernel_avx2(const uint8_t *T, const uint8_t *R, uint8_t *bits,
                        int64_t rows, int16_t B, int16_t A1, int16_t A2) {
    const __m256i a = _mm256_set1_epi16(A1), b = _mm256_set1_epi16(A2);
    const __m256i threshold = _mm256_set1_epi16(-B);
#pragma omp parallel for schedule(static)
    for (int64_t i = 0; i < rows; i += 32) {
        __m256i mask[2];
        for (int j = 0; j < 2; j++) {
            __m256i t = _mm256_cvtepu8_epi16(_mm_loadu_si128((const __m128i *)(T + i + 16*j)));
            __m256i r = _mm256_cvtepu8_epi16(_mm_loadu_si128((const __m128i *)(R + i + 16*j)));
            __m256i z = _mm256_add_epi16(_mm256_mullo_epi16(t,a), _mm256_mullo_epi16(r,b));
            mask[j] = _mm256_cmpgt_epi16(z,threshold);
        }
        /* Restore row order after the lane-local 16-to-8 bit pack. */
        __m256i p = _mm256_permute4x64_epi64(_mm256_packs_epi16(mask[0],mask[1]), 0xd8);
        uint32_t w = (uint32_t)_mm256_movemask_epi8(p);
        memcpy(bits + (i >> 3), &w, sizeof w);
    }
}

/* The input and coefficient bounds validated before dispatch exclude saturation.
   Unpack each T/R pair in registers and apply two signed weights together. */
__attribute__((target("avx512f,avx512bw")))
static void kernel_maddubs(const uint8_t *T, const uint8_t *R, uint8_t *bits,
                          int64_t rows, int16_t B, int16_t A1, int16_t A2) {
    const __m512i ab = _mm512_set1_epi16((uint8_t)A1 | ((uint8_t)A2 << 8));
    const __m512i threshold = _mm512_set1_epi16(-B);
#pragma omp parallel for schedule(static)
    for (int64_t i = 0; i < rows; i += 32) {
        __m512i t = _mm512_cvtepu8_epi16(_mm256_loadu_si256((const __m256i *)(T + i)));
        __m512i r = _mm512_cvtepu8_epi16(_mm256_loadu_si256((const __m256i *)(R + i)));
        __m512i tr = _mm512_or_si512(t, _mm512_slli_epi16(r,8));
        uint32_t w = _mm512_cmpgt_epi16_mask(_mm512_maddubs_epi16(tr,ab),threshold);
        memcpy(bits + (i >> 3), &w, sizeof w);
    }
}

/* AVX-512BW kernel: 32 decisions per int16 vector, 1 bit per decision out. */
__attribute__((target("avx512f,avx512bw")))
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

#endif

/* Preserve the existing AVX-512 default where supported. Calibration uses
   separate, untimed-for-reporting trials on the actual loaded rule and data. */
static kernel select_kernel(const char *mode, const uint8_t *T, const uint8_t *R,
                            uint8_t *out, const uint8_t *ref, int64_t rows,
                            int16_t B, int16_t A1, int16_t A2) {
    kernel options[4];
    int n = 0;
#if CORETEX_X86
    int wide = __builtin_cpu_supports("avx512f") && __builtin_cpu_supports("avx512bw");
    if (wide) options[n++] = (kernel){"avx512",kernel_avx512};
    if (__builtin_cpu_supports("avx2")) options[n++] = (kernel){"avx2",kernel_avx2};
    if (wide && A1 >= INT8_MIN && A1 <= INT8_MAX && A2 >= INT8_MIN && A2 <= INT8_MAX)
        options[n++] = (kernel){"maddubs",kernel_maddubs};
#endif
    options[n] = (kernel){"scalar",kernel_scalar};
    if (!mode || !*mode) return options[0];
    if (strcmp(mode,"auto")) {
        for (int i = 0; i <= n; i++)
            if (!strcmp(mode,options[i].name)) return options[i];
        fail("unavailable or incompatible CORETEX_KERNEL");
    }
    if (n < 2) return options[0];
    double cost[4][5];
    for (int rep = 0; rep < 5; rep++) {
        for (int k = 0; k < n; k++) {
            int i = (k + rep) % n;
            memset(out, 0xa5, rows / 8);
            double t0 = now();
            options[i].run(T, R, out, rows, B, A1, A2);
            cost[i][rep] = now() - t0;
            if (memcmp(out, ref, rows / 8)) fail("calibration bitmap differs from reference");
        }
    }
    int best = 0;
    for (int i = 0; i < n; i++) {
        qsort(cost[i], 5, sizeof(double), cmp_d);
        printf("calibration %s median=%.9g s worst=%.9g s\n",
               options[i].name, cost[i][2], cost[i][4]);
        if (cost[i][2] < 0.97 * cost[0][2] && cost[i][4] <= cost[0][4] &&
            cost[i][2] < cost[best][2])
            best = i;
    }
    return options[best];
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

/* A converted numeric prefix alone does not validate an exported field. */
static intmax_t decimal(const char *text, intmax_t low, intmax_t high, const char *error) {
    char *end;
    errno = 0;
    intmax_t value = strtoimax(text, &end, 10);
    if (errno == ERANGE || end == text || *end || value < low || value > high)
        fail(error);
    return value;
}

static int next_field(FILE *f) {
    int ch;
    do { ch = fgetc(f); } while (ch != EOF && isspace(ch));
    if (ferror(f)) fail("cannot read rule file");
    return ch;
}

static intmax_t read_integer(FILE *f, intmax_t low, intmax_t high, const char *error) {
    char token[sizeof(intmax_t) * CHAR_BIT + 2];
    size_t len = 0;
    for (int ch = next_field(f); ch != EOF && !isspace(ch); ch = fgetc(f)) {
        if (ch == 0 || len == sizeof(token) - 1) fail(error);
        token[len++] = (char)ch;
    }
    token[len] = '\0';
    return decimal(token, low, high, error);
}

typedef struct {
    int n;
    long b, a1, a2;
    uint8_t *t, *r, *decision;
    long long positive;
} rule_data;

static rule_data load_rule(const char *path, int64_t rows) {
    FILE *f = fopen(path, "r");
    if (!f) fail("cannot open rule file");
    if (read_integer(f, INT_MIN, INT_MAX, "bad header") != 2)
        fail("this kernel implements k=2 only");
    const char *coeff = "coefficient outside int16 range";
    rule_data rule;
    rule.b = (long)read_integer(f, INT16_MIN, INT16_MAX, coeff);
    rule.a1 = (long)read_integer(f, INT16_MIN, INT16_MAX, coeff);
    rule.a2 = (long)read_integer(f, INT16_MIN, INT16_MAX, coeff);
    long bound = labs(rule.b) + 127L * (labs(rule.a1) + labs(rule.a2));
    if (bound >= 32767) fail("int16 lane overflow for these coefficients");

    rule.n = (int)read_integer(f, 1, rows < INT_MAX ? rows : INT_MAX, "bad N");
    rule.t = malloc(rule.n);
    rule.r = malloc(rule.n);
    rule.decision = malloc(rule.n);
    if (!rule.t || !rule.r || !rule.decision) fail("out of memory");
    int64_t positive = 0;
    const int64_t copies = rows / rule.n, remainder = rows % rule.n;
    for (int i = 0; i < rule.n; i++) {
        rule.t[i] = (uint8_t)read_integer(f, 0, 127, "invalid first code");
        rule.r[i] = (uint8_t)read_integer(f, 0, 127, "invalid second code");
        rule.decision[i] = (uint8_t)read_integer(f, 0, 1, "invalid decision");
        int bit = rule.b + rule.a1 * rule.t[i] + rule.a2 * rule.r[i] > 0;
        if (bit != rule.decision[i]) fail("rule disagrees with exported decision");
        if (bit) positive += copies + (i < remainder);
    }
    if (read_integer(f, 1, INT64_MAX, "bad footer") != rows)
        fail("rows argument does not match rule file tile total");
    rule.positive = (long long)read_integer(f, 0, rows, "bad positive count");
    if (next_field(f) != EOF) fail("unexpected data after rule footer");
    if (fclose(f) != 0) fail("cannot close rule file");
    if (positive != rule.positive) fail("exported positive count disagrees with rule");
    return rule;
}

int main(int argc, char **argv) {
    if (argc < 2 || argc > 3) fail("usage: kernel_int rule.txt [rows]");
    const char *error = "rows must be a positive multiple of 64 in range";
    int64_t rows = argc == 3 ? (int64_t)decimal(argv[2], 1, INT64_MAX - 65536, error) : 100000000LL;
    if (rows % 64 || (uint64_t)rows > SIZE_MAX) fail(error);

    rule_data rule = load_rule(argv[1], rows);
    int N = rule.n;
    long B = rule.b, A[] = {rule.a1, rule.a2};
    uint8_t *tc = rule.t, *rc = rule.r, *dn = rule.decision;
    long long expected_pos = rule.positive;

    /* tile the N test rows to `rows` rows (row i uses test row i % N) */
    uint8_t *T = malloc(rows), *R = malloc(rows);
    if (!T || !R) fail("out of memory");
    for (int64_t i = 0, j = 0; i < rows; i++) {
        T[i] = tc[j]; R[i] = rc[j];
        if (++j == N) j = 0;
    }

    /* (a,b,c) scalar reference bitmap, integer arithmetic in int32 */
    uint8_t *ref = calloc(rows / 8, 1);
    if (!ref) fail("out of memory");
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

    uint8_t *out = aligned_alloc(64, ((size_t)rows / 8 + 63) & ~(size_t)63);
    uint8_t *cpy = aligned_alloc(64, rows);
    if (!out || !cpy) fail("out of memory (out/cpy)");
    const int REPS = 7;
    int thread_cfg[2] = {1, 4};
    for (int ti = 0; ti < 2; ti++) {
        int nt = thread_cfg[ti];
        omp_set_num_threads(nt);
        kernel selected = select_kernel(getenv("CORETEX_KERNEL"), T, R, out, ref,
                                        rows, (int16_t)B, (int16_t)A[0], (int16_t)A[1]);
        double tt[REPS];
        for (int rep = 0; rep < REPS; rep++) {
            memset(out, 0, rows / 8);
            double t0 = now();
            selected.run(T, R, out, rows, (int16_t)B, (int16_t)A[0], (int16_t)A[1]);
            tt[rep] = now() - t0;
            /* (d) every timed run is compared against the scalar reference */
            if (memcmp(out, ref, rows / 8) != 0) fail("(a) selected bitmap differs from scalar reference");
        }
        qsort(tt, REPS, sizeof(double), cmp_d);
        printf("%s threads=%d  best %.4g dec/s  median %.4g  worst %.4g  (best %.4f s, worst %.4f s)  "
               "bitmap == reference: OK\n",
               selected.name, nt, rows / tt[0], rows / tt[REPS / 2], rows / tt[REPS - 1], tt[0], tt[REPS - 1]);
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
    free(tc); free(rc); free(dn); free(T); free(R); free(ref); free(out); free(cpy);
    return 0;
}
