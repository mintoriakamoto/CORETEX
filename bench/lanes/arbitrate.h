// Per-tool arbitration over one 32-lane verdict word (2 bits per lane).
// Codes: 00 approve, 01 deny, 10 escalate, 11 unused.
// Order: a tool no lane owns escalates; any owning lane with the unused code 11 denies
// (fail closed, so a corrupt or foreign word can never approve); any owning lane that
// denies -> deny; else any that escalates -> escalate; else approve.
#ifndef CORETEX_ARBITRATE_H
#define CORETEX_ARBITRATE_H
#include <stdint.h>

#define M5 0x5555555555555555ull

static inline uint8_t arbitrate(uint64_t w, uint64_t mask) {
    if (!mask) return 2;
    uint64_t lo = w & M5, hi = (w >> 1) & M5, own = mask & M5;
    if (lo & hi & own) return 1;   // unused code 11 in an owning lane: deny
    if (lo & ~hi & own) return 1;
    if (hi & ~lo & own) return 2;
    return 0;
}
#endif
