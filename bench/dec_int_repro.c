// Reproduction of the integer decision kernel shown in the Oct 1 fleet logs.
// Float spec:  z = -0.9 + 4.0*(t/127) - 3.2*(r/127), approve iff z > 0
// Integer:     Z = 1270*z = -1143 + 40t - 32r      (exact: 1270*4/127=40, 1270*3.2/127=32)
// State: 16 bits; t = bits 0-6, r = bits 7-13, blk = bits 14-15 (flags; any flag set -> deny).
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

static inline uint8_t dec_int(uint16_t s) {
    int t = s & 127, r = (s >> 7) & 127, blk = s >> 14;
    int Z = -1143 + 40 * t - 32 * r;
    return (blk == 0) & (Z > 0);
}
static inline uint8_t dec_ref(uint16_t s) {
    int t = s & 127, r = (s >> 7) & 127, blk = s >> 14;
    double z = -0.9 + 4.0 * (t / 127.0) - 3.2 * (r / 127.0);
    return (blk == 0) && (z > 0.0);
}
static double now(void) { struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts); return ts.tv_sec + ts.tv_nsec * 1e-9; }

int main(int argc, char **argv) {
    int mism = 0, approve = 0, minabsZ = 1 << 30;
    for (uint32_t s = 0; s < 65536; s++) {
        mism += dec_int(s) != dec_ref(s);
        approve += dec_int(s);
        int t = s & 127, r = (s >> 7) & 127, Z = -1143 + 40 * t - 32 * r;
        if (abs(Z) < minabsZ) minabsZ = abs(Z);
    }
    printf("exhaustive: %d / 65536 mismatches, %d approvals, min|Z| = %d\n", mism, approve, minabsZ);

    size_t n = argc > 1 ? strtoull(argv[1], 0, 10) : 200000000ULL;
    uint16_t *in = malloc(n * 2); uint8_t *out = malloc(n);
    uint64_t x = 88172645463325252ULL;
    for (size_t i = 0; i < n; i++) { x ^= x << 13; x ^= x >> 7; x ^= x << 17; in[i] = (uint16_t)x; }
    double best = 1e9;
    for (int rep = 0; rep < 5; rep++) {
        double t0 = now();
        #pragma omp parallel for schedule(static)
        for (size_t i = 0; i < n; i++) out[i] = dec_int(in[i]);
        double dt = now() - t0; if (dt < best) best = dt;
    }
    size_t c = 0; for (size_t i = 0; i < n; i++) c += out[i];
    printf("n=%zu  best=%.4fs  %.2fe9 decisions/s  %.1f GB/s (3 B/dec)  approvals=%zu\n",
           n, best, n / best / 1e9, n * 3.0 / best / 1e9, c);
    return mism != 0;
}
