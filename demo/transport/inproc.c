/* (a) In-process C loop: integer decision kernel, no table, no gather.
 * Build: gcc -O3 -march=native -DNDEBUG -o bin/inproc inproc.c
 * Negative control: gcc ... -DCONST=-1141 -o bin/inproc_mutant inproc.c
 * Output: one JSON line per configuration (stdout).
 */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stddef.h>
#include <time.h>

#ifndef CONST
#define CONST (-1143)
#endif
#define REPS 7

static inline int dec(uint16_t s) {
    int t = s & 127, r = (s >> 7) & 127, blk = s >> 14;
    int Z = CONST + 40 * t - 32 * r;
    return (Z > 0) & (blk == 0);
}

/* independent float64 reference, same formula as the spec (NUMBERS.md section 1) */
static inline int fref(uint16_t s) {
    int t = s & 127, r = (s >> 7) & 127, blk = s >> 14;
    double z = -0.9 + 4.0 * (t / 127.0) - 3.2 * (r / 127.0);
    return (z > 0.0) && (blk == 0);
}

__attribute__((noinline)) static void decide_u8(const uint16_t *restrict in, uint8_t *restrict out, size_t n) {
    for (size_t i = 0; i < n; i++) out[i] = (uint8_t)dec(in[i]);
}

__attribute__((noinline)) static void decide_bits(const uint16_t *in, uint8_t *out, size_t n) {
    /* LSB-first packing: bit k of byte j = decision of state 8j+k (matches np.packbits(bitorder='little')) */
    for (size_t i = 0; i < n; i += 8) {
        uint8_t b = 0;
        for (int k = 0; k < 8; k++) b |= (uint8_t)(dec(in[i + k]) << k);
        out[i >> 3] = b;
    }
}

static double now(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec * 1e-9;
}

static uint64_t rs = 88172645463325252ULL;
static inline uint64_t xr(void) { rs ^= rs << 13; rs ^= rs >> 7; rs ^= rs << 17; return rs; }

int main(void) {
    /* exhaustive correctness vs float reference */
    long mism_ex = 0;
    for (uint32_t s = 0; s < 65536; s++) mism_ex += (dec((uint16_t)s) != fref((uint16_t)s));

    static const size_t sizes[2] = {1u << 20, 1u << 26};
    static const int iters_for[2] = {64, 2};
    for (int si = 0; si < 2; si++) {
        size_t n = sizes[si];
        int iters = iters_for[si];
        uint16_t *in = malloc(n * sizeof(uint16_t));
        uint8_t *out = malloc(n);
        uint8_t *outb = malloc(n / 8);
        for (size_t i = 0; i < n; i++) in[i] = (uint16_t)(xr() >> 24);

        /* correctness on the full random array, both output forms */
        decide_u8(in, out, n);
        long mism_rand = 0;
        for (size_t i = 0; i < n; i++) mism_rand += (out[i] != (uint8_t)fref(in[i]));
        decide_bits(in, outb, n);
        long mism_bits = 0;
        for (size_t i = 0; i < n; i++) {
            int bit = (outb[i >> 3] >> (i & 7)) & 1;
            mism_bits += (bit != out[i]);
        }

        for (int form = 0; form < 2; form++) {
            double rep_s[REPS];
            unsigned long long checksum = 0;
            for (int r = 0; r < REPS; r++) {
                double t0 = now();
                for (int it = 0; it < iters; it++) {
                    if (form == 0) decide_u8(in, out, n);
                    else decide_bits(in, outb, n);
                }
                double t1 = now();
                rep_s[r] = (t1 - t0);
            }
            if (form == 0) for (size_t i = 0; i < n; i++) checksum += out[i];
            else for (size_t i = 0; i < n / 8; i++) checksum += outb[i];
            printf("{\"path\":\"%s_n%zu\",\"n_array\":%zu,\"decisions_per_rep\":%zu,\"requests_per_rep\":%d,\"rep_s\":[",
                   form == 0 ? "inproc_c_u8" : "inproc_c_bits1", n, n, n * (size_t)iters, iters);
            for (int r = 0; r < REPS; r++) printf("%s%.9f", r ? "," : "", rep_s[r]);
            printf("],\"mismatch_exhaustive\":%ld,\"mismatch_random\":%ld,\"mismatch_bits_vs_u8\":%ld,\"checked_outputs\":%zu,\"checksum\":%llu,\"const\":%d}\n",
                   mism_ex, mism_rand, mism_bits, n, checksum, (int)CONST);
        }
        free(in); free(out); free(outb);
    }
    return 0;
}
