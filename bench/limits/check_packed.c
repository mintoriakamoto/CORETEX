#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
void decide_packed(const uint16_t* restrict in, uint8_t* restrict out, size_t n);
int main(void) {
    static uint16_t in[65536]; static uint8_t out[65536];
    for (uint32_t s = 0; s < 65536; s++) in[s] = (uint16_t)s;
    decide_packed(in, out, 65536);
    int mism = 0;
    for (uint32_t s = 0; s < 65536; s++) {
        int t = s & 127, r = (s >> 7) & 127;
        int ref = (s >> 14) == 0 && (-0.9 + 4.0 * (t / 127.0) - 3.2 * (r / 127.0)) > 0.0;
        mism += out[s] != ref;
    }
    printf("packed kernel: %d / 65536 mismatches vs float spec\n", mism);
    return mism != 0;
}
