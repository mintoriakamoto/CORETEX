/*
 * Untimed exhaustive check of the k=2 decision rule in rule_k2_bc.txt.
 * gcc -O3 -fopenmp -o test_kernel_int test_kernel_int.c
 * ./test_kernel_int rule_k2_bc.txt
 * Run ./kernel_int rule_k2_bc.txt separately for the full exported row replay.
 */
#define main benchmark_main
#include "kernel_int.c"
#undef main

enum { STATES = 128 * 128 };
static uint8_t t[STATES], r[STATES], out[STATES / 8], expected[STATES / 8];

static void verify(const char *mode, int16_t b, int16_t a1, int16_t a2) {
    kernel k = select_kernel(mode, t, r, out, expected, STATES, b, a1, a2);
    if (mode && strcmp(mode, k.name)) fail("forced kernel not selected");
    memset(out, 0xa5, sizeof out);
    k.run(t, r, out, STATES, b, a1, a2);
    if (memcmp(out, expected, sizeof out)) fail("domain mismatch");
    out[0] ^= 1;
    if (!memcmp(out, expected, sizeof out)) fail("flipped decision went undetected");
    printf("%s (%s), %d threads requested, %d decisions matched\n",
           k.name, mode ? "forced" : "default", omp_get_max_threads(), STATES);
}

int main(int argc, char **argv) {
    if (argc != 2) fail("usage: test_kernel_int rule_k2_bc.txt");
    FILE *file = fopen(argv[1], "r");
    if (!file) fail("cannot open rule");
    int k, b, a1, a2;
    if (fscanf(file, "%d%d%d%d", &k, &b, &a1, &a2) != 4 ||
        k != 2 || b != 1268 || a1 != -40 || a2 != -12)
        fail("expected the exported rule from rule_k2_bc.txt");
    fclose(file);

    /* Integer oracle for every legal code pair, including the Z == 0 ties. */
    for (int i = 0; i < STATES; ++i) {
        t[i] = i / 128;
        r[i] = i % 128;
        int64_t z = b + (int64_t)a1 * t[i] + (int64_t)a2 * r[i];
        if (z > 0) expected[i / 8] |= (uint8_t)(1u << (i % 8));
    }
    for (int threads = 1; threads <= 4; threads *= 4) {
        omp_set_num_threads(threads);
        verify(NULL, b, a1, a2);
        verify("scalar", b, a1, a2);
#if CORETEX_X86
        if (__builtin_cpu_supports("avx2")) verify("avx2", b, a1, a2);
        if (__builtin_cpu_supports("avx512f") && __builtin_cpu_supports("avx512bw")) {
            verify("avx512", b, a1, a2);
            verify("maddubs", b, a1, a2);
        }
#endif
    }
    return 0;
}
