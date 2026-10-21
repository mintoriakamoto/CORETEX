// Test C of PREREG_precomputed.md: stored-state packed kernel (byte out) vs precomputed consumer (1-bit out).
// Build: gcc -O3 -march=native -mprefer-vector-width=512 -fopenmp time_precomp.c dec_packed.c dec_precomp.c -o time_precomp
// Usage: ./time_precomp [n_log2=28] [reps=7]   (run only when load average < 1.0)
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <omp.h>
void decide_packed(const uint16_t* restrict in, uint8_t* restrict out, size_t n);
void decide_precomp(const int16_t* restrict L, uint32_t* restrict out, size_t n);
int16_t encode_state(uint16_t s);
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec * 1e-9; }

int main(int argc, char** argv) {
    size_t n = (size_t)1 << (argc > 1 ? atoi(argv[1]) : 28);
    int reps = argc > 2 ? atoi(argv[2]) : 7;
    int nt = omp_get_max_threads();
    uint16_t* s = aligned_alloc(64, n * 2); int16_t* L = aligned_alloc(64, n * 2);
    uint8_t* ob = aligned_alloc(64, n); uint32_t* om = aligned_alloc(64, n / 8);
    uint64_t x = 88172645463325252ull;
    for (size_t i = 0; i < n; i++) { x ^= x << 13; x ^= x >> 7; x ^= x << 17; s[i] = (uint16_t)x; L[i] = encode_state(s[i]); }
    size_t chunk = (n / nt) & ~(size_t)63;
    double bs = 1e9, bp = 1e9;
    for (int k = 0; k < reps; k++) {
        double t0 = now();
        #pragma omp parallel
        { int id = omp_get_thread_num(); size_t a = id * chunk, len = (id == nt - 1) ? n - a : chunk;
          decide_packed(s + a, ob + a, len); }
        double d = now() - t0; if (d < bs) bs = d;
        t0 = now();
        #pragma omp parallel
        { int id = omp_get_thread_num(); size_t a = id * chunk, len = (id == nt - 1) ? n - a : chunk;
          decide_precomp(L + a, om + a / 32, len); }
        d = now() - t0; if (d < bp) bp = d;
    }
    size_t bad = 0;   // both kernels must agree on every row
    for (size_t i = 0; i < n; i++) bad += ob[i] != ((om[i / 32] >> (i % 32)) & 1);
    printf("threads=%d n=%zu  stored-state %.2fe9/s  precomputed %.2fe9/s  ratio %.2fx  disagreements %zu\n",
           nt, n, n / bs / 1e9, n / bp / 1e9, bs / bp, bad);
    return bad != 0;
}
