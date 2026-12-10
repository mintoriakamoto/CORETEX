// Evaluate all 32 lanes into one u64 verdict word, arbitrate per tool, verify and benchmark.
// Build: gcc -O3 -march=native -fopenmp -I build -I . lanes_kernel.c -o lanes_kernel
// Run:   ./lanes_kernel build/lanes.bin
#include <omp.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "lanes_math.h"
#include "tools.h"
#include "arbitrate.h"
#include "lanes_gate.h"

static uint64_t block_xor(const uint32_t *st, size_t n0, int k) {
    uint64_t w[BLK], acc = 0;
    block_words(st + n0, BLK, k, w);
    for (int i = 0; i < BLK; i++) acc ^= w[i];
    return acc;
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
    lanes_gate g;
    if (lanes_gate_open(&g, path) != 0) { fprintf(stderr, "gate: %s\n", g.why); return 1; }
    lanes_gate_print(&g, stdout);
    lanes_gate_close(&g);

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
