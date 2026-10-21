// Packed-lane decision kernel: 32 int16 states per 512-bit vector. Build with -O3 -march=native -mprefer-vector-width=512 -S
#include <stdint.h>
#include <stddef.h>
void decide_packed(const uint16_t* restrict in, uint8_t* restrict out, size_t n) {
    for (size_t i = 0; i < n; i++) {
        uint16_t s = in[i];
        int16_t t = s & 127, r = (s >> 7) & 127;
        int16_t Z = (int16_t)(40 * t - 32 * r - 1143);
        out[i] = (uint8_t)(((s >> 14) == 0) & (Z > 0));
    }
}
