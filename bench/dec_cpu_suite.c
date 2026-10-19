// CPU suite: integer decision kernel vs byte-identical copy baseline, by output format and thread count.
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <omp.h>

static inline int dec(uint16_t s) {
    int t = s & 127, r = (s >> 7) & 127;
    return (s >> 14 == 0) & (-1143 + 40 * t - 32 * r > 0);
}
static double now(void) { struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts); return ts.tv_sec + ts.tv_nsec * 1e-9; }
static volatile size_t sink;

#define BEST(expr) ({ double b = 1e9; for (int k = 0; k < 7; k++) { double t0 = now(); expr; double d = now() - t0; if (d < b) b = d; } b; })

int main(void) {
    size_t n = 400000000ULL;
    uint16_t *in = aligned_alloc(64, n * 2); uint8_t *out = aligned_alloc(64, n);
    uint64_t x = 88172645463325252ULL;
    for (size_t i = 0; i < n; i++) { x ^= x << 13; x ^= x >> 7; x ^= x << 17; in[i] = (uint16_t)x; }
    memset(out, 0, n);

    int maxt = omp_get_max_threads();
    printf("n=%zu  threads=%d\n%-8s %-22s %10s %10s %8s\n", n, maxt, "threads", "kernel", "e9 dec/s", "GB/s", "vs copy");
    for (int th = 1; th <= maxt; th *= 2) {
        omp_set_num_threads(th);
        double tc = BEST({
            _Pragma("omp parallel for schedule(static)")
            for (size_t i = 0; i < n; i++) out[i] = (uint8_t)in[i]; });
        double tu = BEST({
            _Pragma("omp parallel for schedule(static)")
            for (size_t i = 0; i < n; i++) out[i] = dec(in[i]); });
        double tr = BEST({ size_t c = 0;
            _Pragma("omp parallel for reduction(+:c) schedule(static)")
            for (size_t i = 0; i < n; i++) c += dec(in[i]);
            sink = c; });
        double trc = BEST({ size_t c = 0;
            _Pragma("omp parallel for reduction(+:c) schedule(static)")
            for (size_t i = 0; i < n; i++) c += in[i] & 1;
            sink = c; });
        printf("%-8d %-22s %10.2f %10.1f %8s\n", th, "copy (3 B/elem)", n / tc / 1e9, 3.0 * n / tc / 1e9, "1.00x");
        printf("%-8d %-22s %10.2f %10.1f %7.2fx\n", th, "decide u8 out (3 B)", n / tu / 1e9, 3.0 * n / tu / 1e9, tu / tc);
        printf("%-8d %-22s %10.2f %10.1f %8s\n", th, "read-only base (2 B)", n / trc / 1e9, 2.0 * n / trc / 1e9, "1.00x");
        printf("%-8d %-22s %10.2f %10.1f %7.2fx\n", th, "decide count (2 B)", n / tr / 1e9, 2.0 * n / tr / 1e9, tr / trc);
    }
    // exhaustive correctness vs float spec
    int mism = 0;
    for (uint32_t s = 0; s < 65536; s++) {
        int t = s & 127, r = (s >> 7) & 127;
        int ref = (s >> 14 == 0) && (-0.9 + 4.0 * (t / 127.0) - 3.2 * (r / 127.0) > 0.0);
        mism += dec(s) != ref;
    }
    printf("exhaustive: %d / 65536 mismatches\n", mism);
    return mism != 0;
}
