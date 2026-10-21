// Consumer for the precomputed linear term: approve iff L >= 143, where the producer emits
// L = 5t - 4r (unflagged) or -32768 (flagged). 32 decisions per 512-bit compare, 1-bit mask out.
// Build: gcc -O3 -march=native -mprefer-vector-width=512
#include <immintrin.h>
#include <stdint.h>
#include <stddef.h>

// Producer-side encoding of one 16-bit state.
int16_t encode_state(uint16_t s) {
    int t = s & 127, r = (s >> 7) & 127;
    return (s >> 14) ? INT16_MIN : (int16_t)(5 * t - 4 * r);
}

// n must be a multiple of 32. out holds n/32 masks.
void decide_precomp(const int16_t* restrict L, uint32_t* restrict out, size_t n) {
    const __m512i thr = _mm512_set1_epi16(143);
    for (size_t i = 0; i < n; i += 32) {
        __m512i v = _mm512_loadu_si512((const void*)(L + i));
        out[i / 32] = (uint32_t)_mm512_cmpge_epi16_mask(v, thr);
    }
}
