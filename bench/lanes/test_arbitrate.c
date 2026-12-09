// Proves the per-tool merge rule in arbitrate.h, including that the unused code 11 denies.
// Build and run: gcc -O2 -I . test_arbitrate.c -o build/test_arbitrate && build/test_arbitrate
#include <stdint.h>
#include <stdio.h>
#include "arbitrate.h"

enum { APPROVE = 0, DENY = 1, ESCALATE = 2 };
static int fails = 0;

// Reference: read each lane's 2-bit code one at a time, exactly as the patent draft states it.
static uint8_t reference(uint64_t w, uint64_t mask) {
    int owned = 0, deny = 0, esc = 0;
    for (int m = 0; m < 32; m++) {
        if (!((mask >> (2 * m)) & 3)) continue;
        owned = 1;
        unsigned c = (w >> (2 * m)) & 3;
        if (c == 1 || c == 3) deny = 1;      // 11 is assigned to no verdict: treat as deny
        else if (c == 2) esc = 1;
    }
    if (!owned) return ESCALATE;
    return deny ? DENY : esc ? ESCALATE : APPROVE;
}

static uint64_t lanes(const unsigned *c, int n) { uint64_t w = 0; for (int i = 0; i < n; i++) w |= (uint64_t)c[i] << (2 * i); return w; }
static uint64_t own(int m) { return 3ull << (2 * m); }

static void check(const char *name, uint64_t w, uint64_t mask, uint8_t want) {
    uint8_t got = arbitrate(w, mask);
    if (got != want) { printf("FAIL %s: got %u want %u\n", name, got, want); fails++; }
    else printf("ok   %s\n", name);
}

int main(void) {
    // Named cases.
    check("code 11 in the one owning lane denies", lanes((unsigned[]){3}, 1), own(0), DENY);
    check("code 11 beats approve in another owning lane", lanes((unsigned[]){0, 3}, 2), own(0) | own(1), DENY);
    check("code 11 beats escalate in another owning lane", lanes((unsigned[]){2, 3}, 2), own(0) | own(1), DENY);
    check("code 11 in a lane the tool does not own is ignored", lanes((unsigned[]){0, 3}, 2), own(0), APPROVE);
    check("all 32 lanes code 11, tool owned by lane 31", ~0ull, own(31), DENY);
    check("deny beats escalate", lanes((unsigned[]){2, 1}, 2), own(0) | own(1), DENY);
    check("escalate beats approve", lanes((unsigned[]){0, 2}, 2), own(0) | own(1), ESCALATE);
    check("all owning lanes approve", lanes((unsigned[]){0, 0, 1}, 3), own(0) | own(1), APPROVE);
    check("tool owned by no lane escalates", ~0ull, 0, ESCALATE);

    // Exhaustive over 3 lanes: every code in every lane x every ownership pattern.
    long n = 0, bad = 0;
    for (unsigned w = 0; w < 64; w++)
        for (unsigned o = 0; o < 8; o++) {
            uint64_t mask = 0;
            for (int m = 0; m < 3; m++) if (o >> m & 1) mask |= own(m);
            n++; bad += arbitrate(w, mask) != reference(w, mask);
        }
    printf("%s exhaustive 3-lane: %ld cases, %ld differ from reference\n", bad ? "FAIL" : "ok  ", n, bad);
    fails += bad != 0;

    // Random full 32-lane words and masks.
    uint64_t x = 0x9E3779B97F4A7C15ull; n = 0; bad = 0;
    for (int i = 0; i < 2000000; i++) {
        x ^= x << 13; x ^= x >> 7; x ^= x << 17; uint64_t w = x;
        x ^= x << 13; x ^= x >> 7; x ^= x << 17; uint64_t pick = x & x >> 3;   // sparse ownership
        uint64_t mask = 0;
        for (int m = 0; m < 32; m++) if (pick >> m & 1) mask |= own(m);
        n++; bad += arbitrate(w, mask) != reference(w, mask);
    }
    printf("%s random 32-lane: %ld cases, %ld differ from reference\n", bad ? "FAIL" : "ok  ", n, bad);
    fails += bad != 0;

    printf(fails ? "\n%d check(s) FAILED\n" : "\nall checks passed\n", fails);
    return fails != 0;
}
