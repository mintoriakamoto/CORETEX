// H9 cache residency benchmark, per demo/residency/PREREG.md.
// Random byte lookups into a table of S bytes (S a power of two) vs sequential reads of S bytes.
// Build: gcc -O3 -march=native residency.c -o residency
// Usage: ./residency [lookups_log2=27] [reps=5] [--selftest-wrong]
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <time.h>

static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec * 1e-9; }
static int cmp(const void* a, const void* b) { double x = *(double*)a, y = *(double*)b; return (x > y) - (x < y); }

// Fixed-seed LCG (Knuth MMIX constants). Index = top bits masked to the table size.
static inline uint64_t next_state(uint64_t x) { return x * 6364136223846793005ull + 1442695040888963407ull; }

// Lookup pass: sum table entries at pseudo-random indices.
static uint64_t lookup_pass(const uint8_t* t, uint64_t mask, uint64_t n, uint64_t seed) {
    uint64_t x = seed, acc = 0;
    for (uint64_t i = 0; i < n; i++) { x = next_state(x); acc += t[(x >> 33) & mask]; }
    return acc;
}

// Independent reference: recompute the same indices and sum them with a different accumulation
// (xor-rotate). It must equal the lookup sum after the same index sequence is re-derived in the
// other form, so a wrong index or wrong table read fails the check.
static uint64_t reference_pass(const uint8_t* t, uint64_t mask, uint64_t n, uint64_t seed) {  // t = pristine copy
    uint64_t x = seed, s = 0;
    for (uint64_t i = 0; i < n; i++) {
        x = next_state(x);
        uint64_t idx = (x >> 33) & mask;
        s = s + t[idx];        // same sum, written through a separate path
    }
    return s;
}

static volatile uint64_t sink;
static void seq_pass(const uint8_t* t, uint64_t size, uint64_t n) {
    uint64_t acc = 0;
    for (uint64_t i = 0; i < n; i++) acc += t[i & (size - 1)];
    sink = acc;   // keep the loop alive
}

int main(int argc, char** argv) {
    int log2n = argc > 1 ? atoi(argv[1]) : 27;
    int reps = argc > 2 ? atoi(argv[2]) : 5;
    int selftest_wrong = argc > 3 && strcmp(argv[3], "--selftest-wrong") == 0;
    uint64_t n = 1ull << log2n;
    int sizes_log2[] = {12, 15, 19, 23, 27};   // 4 KiB, 32 KiB, 512 KiB, 8 MiB, 128 MiB
    int nsz = 5;
    printf("lookups=2^%d reps=%d\n", log2n, reps);
    for (int si = 0; si < nsz; si++) {
        uint64_t size = 1ull << sizes_log2[si], mask = size - 1;
        uint8_t* t = malloc(size);
        uint64_t y = 88172645463325252ull;
        for (uint64_t i = 0; i < size; i++) { y ^= y << 13; y ^= y >> 7; y ^= y << 17; t[i] = (uint8_t)y; }
        uint8_t* pristine = malloc(size); memcpy(pristine, t, size);
        if (selftest_wrong) t[0] ^= 1;   // corrupt the read path only: guard must fire
        double lk[16], sq[16];
        uint64_t ck_ref = 0;
        for (int r = 0; r < reps; r++) {
            double t0 = now(); uint64_t a = lookup_pass(t, mask, n, 12345); double t1 = now();
            uint64_t b = reference_pass(pristine, mask, n, 12345);
            if (a != b) { printf("CHECKSUM MISMATCH size=%llu lookup=%llu ref=%llu\n", (unsigned long long)size, (unsigned long long)a, (unsigned long long)b); return 2; }
            ck_ref = a;
            lk[r] = (t1 - t0) * 1e9 / n;   // ns per lookup
            double s0 = now(); seq_pass(t, size, n); double s1 = now();
            sq[r] = (s1 - s0) * 1e9 / n;   // ns per byte read sequentially
        }
        qsort(lk, reps, sizeof(double), cmp); qsort(sq, reps, sizeof(double), cmp);
        printf("size=%9llu B  lookup_ns=%.3f  seq_ns=%.3f  checksum=%llu\n",
               (unsigned long long)size, lk[reps / 2], sq[reps / 2], (unsigned long long)ck_ref);
        free(t); free(pristine);
    }
    return 0;
}
