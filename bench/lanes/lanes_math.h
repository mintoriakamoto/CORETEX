// The 32 lanes computed directly from the compiled integers in lanes.h (no table).
// Shared by lanes_kernel.c and lanes_gate.h so both run exactly the same arithmetic.
#ifndef CORETEX_LANES_MATH_H
#define CORETEX_LANES_MATH_H
#include <stddef.h>
#include <stdint.h>
#include "lanes.h"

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

// Reference: 64-bit arithmetic, one state at a time.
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

// First k lanes in 32-bit arithmetic (needs init32()).
static inline uint64_t word_k(uint32_t s, int k) {
    int32_t t = (s >> 10) & 255, r = (s >> 2) & 255, nu = (s >> 1) & 1, un = s & 1;
    uint64_t w = 0;
    for (int m = 0; m < k; m++) {
        int32_t z = W32[0][m] + W32[1][m] * t + W32[2][m] * r + W32[3][m] * nu + W32[4][m] * un;
        w |= (uint64_t)(z >= HI32[m] ? 0 : (z <= LO32[m] ? 1 : 2)) << (2 * m);
    }
    return w;
}

// Lane-outer, row-inner over up to BLK states so the compiler can vectorize (needs init32()).
#define BLK 1024
static inline void block_words(const uint32_t *st, int cnt, int k, uint64_t *w) {
    int32_t t[BLK], r[BLK], nu[BLK], un[BLK];
    for (int i = 0; i < cnt; i++) {
        uint32_t s = st[i];
        t[i] = (s >> 10) & 255; r[i] = (s >> 2) & 255; nu[i] = (s >> 1) & 1; un[i] = s & 1; w[i] = 0;
    }
    for (int m = 0; m < k; m++) {
        const int32_t b = W32[0][m], wt = W32[1][m], wr = W32[2][m], wn = W32[3][m], wu = W32[4][m], lo = LO32[m], hi = HI32[m];
        const int sh = 2 * m;
        for (int i = 0; i < cnt; i++) {
            int32_t z = b + wt * t[i] + wr * r[i] + wn * nu[i] + wu * un[i];
            uint64_t v = (uint64_t)((z < hi) + (z < hi) * (z > lo));  // 0 approve, 1 deny, 2 escalate
            w[i] |= v << sh;
        }
    }
}
#endif
