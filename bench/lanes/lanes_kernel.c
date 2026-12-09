// Evaluate all 32 lanes into one u64 verdict word, arbitrate per tool, verify and benchmark.
// Build: gcc -O3 -march=native -fopenmp -I build -I . lanes_kernel.c -o lanes_kernel
// Run:   ./lanes_kernel build/lanes.bin
#include <omp.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "lanes.h"
#include "tools.h"
#include "arbitrate.h"

// Every one of the 32 slots must hold a real policy. build_lanes.py refuses to write a
// build with an empty slot unless run with --allow-empty, and this stops the compile too.
#if !defined(LANE_EMPTY_MASK)
#error "lanes.h is from an older build_lanes.py: rebuild it so empty slots are checked"
#elif LANE_EMPTY_MASK != 0 && !defined(ALLOW_EMPTY_LANES)
#error "lanes.h has empty policy slots (see LANE_EMPTY_MASK and build_lanes.py output); fill them or compile with -DALLOW_EMPTY_LANES"
#endif

static int32_t W32[5][NLANES], LO32[NLANES], HI32[NLANES];

static void init32(void) {
    for (int m = 0; m < NLANES; m++) {
        W32[0][m] = (int32_t)B[m]; W32[1][m] = (int32_t)WT[m]; W32[2][m] = (int32_t)WR[m];
        W32[3][m] = (int32_t)WN[m]; W32[4][m] = (int32_t)WU[m];
        LO32[m] = (int32_t)LO[m]; HI32[m] = (int32_t)HI[m];
    }
}

static inline uint64_t word_k(uint32_t s, int k) {
    int32_t t = (s >> 10) & 255, r = (s >> 2) & 255, nu = (s >> 1) & 1, un = s & 1;
    uint64_t w = 0;
    for (int m = 0; m < k; m++) {
        int32_t z = W32[0][m] + W32[1][m] * t + W32[2][m] * r + W32[3][m] * nu + W32[4][m] * un;
        w |= (uint64_t)(z >= HI32[m] ? 0 : (z <= LO32[m] ? 1 : 2)) << (2 * m);
    }
    return w;
}

// Lane-outer, row-inner: each lane runs over a block of rows so the compiler can vectorize.
#define BLK 1024
static uint64_t block_xor(const uint32_t *st, size_t n0, int k) {
    int32_t t[BLK], r[BLK], nu[BLK], un[BLK];
    uint64_t w[BLK], acc = 0;
    for (int i = 0; i < BLK; i++) {
        uint32_t s = st[n0 + i];
        t[i] = (s >> 10) & 255; r[i] = (s >> 2) & 255; nu[i] = (s >> 1) & 1; un[i] = s & 1; w[i] = 0;
    }
    for (int m = 0; m < k; m++) {
        const int32_t b = W32[0][m], wt = W32[1][m], wr = W32[2][m], wn = W32[3][m], wu = W32[4][m], lo = LO32[m], hi = HI32[m];
        const int sh = 2 * m;
        for (int i = 0; i < BLK; i++) {
            int32_t z = b + wt * t[i] + wr * r[i] + wn * nu[i] + wu * un[i];
            uint64_t v = (uint64_t)((z < hi) + (z < hi) * (z > lo));  // 0 approve, 1 deny, 2 escalate
            w[i] |= v << sh;
        }
    }
    for (int i = 0; i < BLK; i++) acc ^= w[i];
    return acc;
}

static inline uint64_t word_arith(uint32_t s) {
    long long t = (s >> 10) & 255, r = (s >> 2) & 255, nu = (s >> 1) & 1, un = s & 1;
    uint64_t w = 0;
    for (int m = 0; m < NLANES; m++) {
        long long z = B[m] + WT[m] * t + WR[m] * r + WN[m] * nu + WU[m] * un;
        uint64_t v = z >= HI[m] ? 0 : (z <= LO[m] ? 1 : 2);
        w |= v << (2 * m);
    }
    return w;
}

int main(int argc, char **argv) {
    const char *path = argc > 1 ? argv[1] : "build/lanes.bin";
    uint64_t *T = aligned_alloc(64, sizeof(uint64_t) << 18);
    FILE *f = fopen(path, "rb");
    if (!f || fread(T, 8, 1 << 18, f) != (1 << 18)) { fprintf(stderr, "cannot read %s\n", path); return 1; }
    fclose(f);

    init32();
    size_t mism = 0;
    for (uint32_t s = 0; s < (1u << 18); s++) mism += (T[s] != word_arith(s)) + (T[s] != word_k(s, NLANES));
    printf("lanes=%d tools=%d table=%zu bytes\n", NLANES, NTOOLS, sizeof(uint64_t) << 18);
    printf("verify: %zu / 262144 states differ between C arithmetic and the Python-compiled table\n", mism);
    size_t c3 = 0;
    for (uint32_t s = 0; s < (1u << 18); s++) { uint64_t w = T[s]; c3 += __builtin_popcountll(w & (w >> 1) & M5); }
    printf("unused code 11: %zu lane verdicts in the table (each one denies)\n", c3);
    printf("spec: %s\n", LANES_SPEC_SHA256);

    size_t n = (size_t)1 << 26;
    uint32_t *st = aligned_alloc(64, n * 4);
    uint8_t *tl = aligned_alloc(64, n), *o1 = aligned_alloc(64, n), *o2 = aligned_alloc(64, n);
#pragma omp parallel for
    for (size_t i = 0; i < n; i++) {
        uint64_t x = (i + 1) * 0x9E3779B97F4A7C15ull; x ^= x >> 31;
        st[i] = (uint32_t)(x & 0x3FFFF); tl[i] = (uint8_t)((x >> 20) % NTOOLS);
    }
    double best[2] = {1e30, 1e30};
    for (int rep = 0; rep <= 3; rep++) {
        double t0 = omp_get_wtime();
#pragma omp parallel for
        for (size_t i = 0; i < n; i++) o1[i] = arbitrate(word_arith(st[i]), TOOL_MASK[tl[i]]);
        double a = omp_get_wtime() - t0;
        t0 = omp_get_wtime();
#pragma omp parallel for
        for (size_t i = 0; i < n; i++) o2[i] = arbitrate(T[st[i]], TOOL_MASK[tl[i]]);
        double b = omp_get_wtime() - t0;
        if (rep) { if (a < best[0]) best[0] = a; if (b < best[1]) best[1] = b; }
    }
    size_t diff = 0, cnt[3] = {0, 0, 0};
    for (size_t i = 0; i < n; i++) { diff += o1[i] != o2[i]; cnt[o2[i]]++; }
    printf("arbitrated tool calls: %zu  (arith vs table disagree: %zu)\n", n, diff);
    printf("  approve %.1f%%  deny %.1f%%  escalate %.1f%%\n", 100.0 * cnt[0] / n, 100.0 * cnt[1] / n, 100.0 * cnt[2] / n);
    printf("  32-lane arithmetic + arbitration: %.3e calls/s = %.3e lane-verdicts/s\n", n / best[0], 32.0 * n / best[0]);
    printf("  2 MB joint table   + arbitration: %.3e calls/s = %.3e lane-verdicts/s  (%.2fx vs arithmetic)\n",
           n / best[1], 32.0 * n / best[1], best[0] / best[1]);

    printf("\ncrossover: compute k lanes (int32) vs one 2 MB table read, per call, no arbitration\n");
    printf("%6s %16s %16s %16s %10s\n", "lanes", "arith/row", "arith/block", "table", "winner");
    for (int k = 1; k <= NLANES; k *= 2) {
        double ba = 1e30, bt = 1e30, bb = 1e30; uint64_t sa = 0, stt = 0, sb = 0;
        for (int rep = 0; rep <= 3; rep++) {
            uint64_t acc = 0, mk = k == 32 ? ~0ull : ((1ull << (2 * k)) - 1);
            double t0 = omp_get_wtime();
#pragma omp parallel for reduction(^:acc)
            for (size_t i = 0; i < n; i++) acc ^= word_k(st[i], k);
            double a = omp_get_wtime() - t0; sa = acc; acc = 0;
            t0 = omp_get_wtime();
#pragma omp parallel for reduction(^:acc)
            for (size_t i = 0; i < n; i++) acc ^= T[st[i]] & mk;
            double b = omp_get_wtime() - t0; stt = acc; acc = 0;
            t0 = omp_get_wtime();
#pragma omp parallel for reduction(^:acc) schedule(static)
            for (size_t j = 0; j < n / BLK; j++) acc ^= block_xor(st, j * BLK, k);
            double c = omp_get_wtime() - t0; sb = acc;
            if (rep) { if (a < ba) ba = a; if (b < bt) bt = b; if (c < bb) bb = c; }
        }
        double barith = ba < bb ? ba : bb;
        printf("%6d %16.3e %16.3e %16.3e %10s%s\n", k, n / ba, n / bb, n / bt, barith <= bt ? "arith" : "table",
               (sa == stt && sb == stt) ? "" : "  (checksum mismatch!)");
    }
    return (int)(mism || diff || c3);
}
