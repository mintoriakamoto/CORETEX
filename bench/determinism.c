// Hash every decision over all 65,536 states plus 2^24 pseudo-random rows.
// Build the same file with different compilers/flags; identical hashes = bit-exact.
#include <stdint.h>
#include <stdio.h>

#define LO (-2000)
#define HI 2000
static inline uint8_t decide(uint8_t t, uint8_t r) {
    int z = -1143 + 40 * (int)t - 32 * (int)r;
    return z >= HI ? 0 : (z <= LO ? 1 : 2);
}

int main(void) {
    uint64_t h = 1469598103934665603ull;
    for (uint32_t s = 0; s < 65536; s++) { h ^= decide(s >> 8, s & 255); h *= 1099511628211ull; }
    for (uint64_t i = 0; i < (1u << 24); i++) {
        uint64_t x = (i + 1) * 0x9E3779B97F4A7C15ull;
        x ^= x >> 31;
        h ^= decide((uint8_t)x, (uint8_t)(x >> 8));
        h *= 1099511628211ull;
    }
    printf("%016llx\n", (unsigned long long)h);
    return 0;
}
