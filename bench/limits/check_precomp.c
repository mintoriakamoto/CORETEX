#include <stdint.h>
#include <stdio.h>
int16_t encode_state(uint16_t s);
void decide_precomp(const int16_t* restrict L, uint32_t* restrict out, size_t n);
int main(void) {
    static int16_t L[65536]; static uint32_t m[2048];
    for (uint32_t s = 0; s < 65536; s++) L[s] = encode_state((uint16_t)s);
    decide_precomp(L, m, 65536);
    int mism = 0;
    for (uint32_t s = 0; s < 65536; s++) {
        int t = s & 127, r = (s >> 7) & 127;
        int ref = (s >> 14) == 0 && (-0.9 + 4.0 * (t / 127.0) - 3.2 * (r / 127.0)) > 0.0;
        mism += (int)((m[s / 32] >> (s % 32)) & 1) != ref;
    }
    printf("precomputed consumer: %d / 65536 mismatches vs float spec\n", mism);
    return mism != 0;
}
