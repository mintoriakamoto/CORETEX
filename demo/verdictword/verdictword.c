// verdictword.c -- M=32 integer linear experts over one 16-bit state.
//
// Expert k (k = 0..31) on state s (t = bits 0-6, r = bits 7-13, blk = bits 14-15):
//   m_k = A[k]*t - B[k]*r - C[k]                  (small integer coefficients, seeded)
//   code_k = 01 (deny)     if blk != 0            (flag rule: any flag denies every expert)
//          = 10 (escalate) if |m_k| <= BAND       (band below which the margin is too small)
//          = 00 (approve)  if m_k > 0
//          = 01 (deny)     otherwise
// Outputs per state:
//   u32 mask : bit k = 1 iff code_k == 00   (approve bit only)
//   u64 codes: 2 bits per expert, bits [2k+1:2k] = code_k
// Consensus per row (2 bits in a u8):
//   bit0 = strict majority of the 32 experts approve (popcount(mask) > 16)
//   bit1 = any expert denies (some code_k == 01)
//
// Build: gcc -O3 -march=native -fopenmp -o verdictword verdictword.c
// Run:   ./verdictword

#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>
#include <immintrin.h>

#define M 32
#define BAND 16
#define NRAND 100000000ull
#define NBENCH (1ull << 23)
#define REPS 7

static int16_t A[M], B[M], C[M];

static uint64_t splitmix(uint64_t x) {
    x += 0x9E3779B97F4A7C15ull;
    x = (x ^ (x >> 30)) * 0xBF58476D1CE4E5B9ull;
    x = (x ^ (x >> 27)) * 0x94D049BB133111EBull;
    return x ^ (x >> 31);
}

static void init_experts(uint64_t seed) {
    uint64_t s = seed;
    for (int k = 0; k < M; k++) {
        s = splitmix(s + (uint64_t)k);
        uint32_t x = (uint32_t)(s >> 33);
        A[k] = (int16_t)(1 + x % 8);               // 1..8
        B[k] = (int16_t)(1 + (x / 8) % 8);         // 1..8
        C[k] = (int16_t)((int)((x / 64) % 401) - 200); // -200..200
    }
}

// ---------- scalar reference: one expert at a time, no bit tricks ----------
static void ref_state(uint16_t s, uint32_t *m32, uint64_t *c64, uint8_t *cons) {
    int t = s & 127, r = (s >> 7) & 127, blk = s >> 14;
    uint32_t mask = 0;
    uint64_t code = 0;
    int approvals = 0, anydeny = 0;
    for (int k = 0; k < M; k++) {
        int m = A[k] * t - B[k] * r - C[k];
        int ck;
        if (blk)                       ck = 1;  // flag rule
        else if (m <= BAND && m >= -BAND) ck = 2;  // escalate
        else if (m > 0)                ck = 0;  // approve
        else                           ck = 1;  // deny
        code |= (uint64_t)ck << (2 * k);
        if (ck == 0) { mask |= 1u << k; approvals++; }
        if (ck == 1) anydeny = 1;
    }
    *m32 = mask;
    *c64 = code;
    *cons = (uint8_t)((approvals > M / 2 ? 1 : 0) | (anydeny << 1));
}

// ---------- AVX-512: one state per call, lanes = 32 experts (int16) ----------
static inline __attribute__((always_inline))
void avx_state(uint16_t s, __m512i vA, __m512i vB, __m512i vC, __m512i vBand,
               uint32_t *m32, uint64_t *c64) {
    __m512i T = _mm512_set1_epi16((short)(s & 127));
    __m512i R = _mm512_set1_epi16((short)((s >> 7) & 127));
    __m512i m = _mm512_sub_epi16(_mm512_sub_epi16(_mm512_mullo_epi16(vA, T),
                                                  _mm512_mullo_epi16(vB, R)), vC);
    __mmask32 pos = _mm512_cmpgt_epi16_mask(m, _mm512_setzero_si512());
    __mmask32 esc = _mm512_cmple_epi16_mask(_mm512_abs_epi16(m), vBand);
    uint32_t keep = 0u - (uint32_t)((s >> 14) == 0);   // all-ones iff blk == 0 (branchless)
    __mmask32 appr = (pos & ~esc) & keep;
    esc &= keep;
    __mmask32 deny = ~(appr | esc);
    uint64_t lo = _pdep_u64((uint64_t)deny, 0x5555555555555555ull);
    uint64_t hi = _pdep_u64((uint64_t)esc,  0xAAAAAAAAAAAAAAAAull);
    *m32 = (uint32_t)appr;
    *c64 = lo | hi;
}

static inline __attribute__((always_inline))
uint8_t consensus_from(uint32_t mask, uint64_t code) {
    uint8_t maj = (uint8_t)(__builtin_popcount(mask) > M / 2);
    uint64_t lo = code & 0x5555555555555555ull;
    uint64_t hi = (code >> 1) & 0x5555555555555555ull;
    uint8_t anydeny = (uint8_t)((lo & ~hi) != 0);
    return (uint8_t)(maj | (anydeny << 1));
}

// Recover the approve mask from the 2-bit codes (independent of the packing path).
static uint32_t decode_approve(uint64_t c) {
    uint64_t nz = (c | (c >> 1)) & 0x5555555555555555ull;   // pair nonzero -> bit set
    uint64_t zero_pairs = ~nz & 0x5555555555555555ull;      // pair == 00
    return (uint32_t)_pext_u64(zero_pairs, 0x5555555555555555ull);
}

// Returns bitmask of failures: 1=mask, 2=codes, 4=consensus, 8=decode-consistency
static inline int check_one(uint16_t s, __m512i vA, __m512i vB, __m512i vC, __m512i vBand) {
    uint32_t rm; uint64_t rc; uint8_t rcons;
    ref_state(s, &rm, &rc, &rcons);
    uint32_t am; uint64_t ac;
    avx_state(s, vA, vB, vC, vBand, &am, &ac);
    int f = 0;
    if (rm != am) f |= 1;
    if (rc != ac) f |= 2;
    if (rcons != consensus_from(am, ac)) f |= 4;
    if (decode_approve(ac) != am) f |= 8;
    return f;
}

// ---------- benchmark kernels ----------
static double run_mode(int mode, int nt, const uint16_t *in, uint32_t *o32, uint64_t *o64,
                       uint8_t *o8, size_t n, uint64_t *acc_out) {
    __m512i vA = _mm512_loadu_si512((const void *)A);
    __m512i vB = _mm512_loadu_si512((const void *)B);
    __m512i vC = _mm512_loadu_si512((const void *)C);
    __m512i vBand = _mm512_set1_epi16(BAND);
    uint64_t acc = 0;
    omp_set_num_threads(nt);
    double t0 = omp_get_wtime();
    switch (mode) {
    case 0: // u32 mask out (4 B/row)
        #pragma omp parallel for schedule(static)
        for (size_t i = 0; i < n; i++) {
            uint32_t am; uint64_t ac;
            avx_state(in[i], vA, vB, vC, vBand, &am, &ac);
            o32[i] = am;
        }
        break;
    case 1: // u64 2-bit codes out (8 B/row)
        #pragma omp parallel for schedule(static)
        for (size_t i = 0; i < n; i++) {
            uint32_t am; uint64_t ac;
            avx_state(in[i], vA, vB, vC, vBand, &am, &ac);
            o64[i] = ac;
        }
        break;
    case 2: // u64 codes + consensus u8 out (9 B/row)
        #pragma omp parallel for schedule(static)
        for (size_t i = 0; i < n; i++) {
            uint32_t am; uint64_t ac;
            avx_state(in[i], vA, vB, vC, vBand, &am, &ac);
            o64[i] = ac;
            o8[i] = consensus_from(am, ac);
        }
        break;
    case 3: // consensus only, count-only (0 B/row out)
        #pragma omp parallel for schedule(static) reduction(+:acc)
        for (size_t i = 0; i < n; i++) {
            uint32_t am; uint64_t ac;
            avx_state(in[i], vA, vB, vC, vBand, &am, &ac);
            acc += consensus_from(am, ac);
        }
        break;
    case 4: // copy baseline: read u16, write u64 (8 B/row out), same bytes as mode 1
        #pragma omp parallel for schedule(static)
        for (size_t i = 0; i < n; i++) o64[i] = in[i];
        break;
    }
    double dt = omp_get_wtime() - t0;
    *acc_out = acc;
    return dt;
}

static int cmp_d(const void *a, const void *b) {
    double x = *(const double *)a, y = *(const double *)b;
    return (x > y) - (x < y);
}

int main(void) {
    init_experts(0x5EED1234ull);
    printf("experts M=%d BAND=%d flag-rule=deny-all\n", M, BAND);
    printf("coeffs (A,B,C):");
    for (int k = 0; k < M; k++) printf(" (%d,%d,%d)", A[k], B[k], C[k]);
    printf("\n");

    __m512i vA = _mm512_loadu_si512((const void *)A);
    __m512i vB = _mm512_loadu_si512((const void *)B);
    __m512i vC = _mm512_loadu_si512((const void *)C);
    __m512i vBand = _mm512_set1_epi16(BAND);

    // ---- 1. exhaustive 65,536 states ----
    uint64_t exh_fail = 0, exh_m = 0, exh_c = 0, exh_cons = 0, exh_dec = 0;
    uint64_t code_hist[3] = {0, 0, 0};
    uint64_t approve_per_expert[M];
    memset(approve_per_expert, 0, sizeof approve_per_expert);
    for (uint32_t s = 0; s < 65536; s++) {
        int f = check_one((uint16_t)s, vA, vB, vC, vBand);
        if (f) exh_fail++;
        if (f & 1) exh_m++;
        if (f & 2) exh_c++;
        if (f & 4) exh_cons++;
        if (f & 8) exh_dec++;
        uint32_t rm; uint64_t rc; uint8_t rcons;
        ref_state((uint16_t)s, &rm, &rc, &rcons);
        for (int k = 0; k < M; k++) {
            int ck = (int)((rc >> (2 * k)) & 3);
            if (ck < 3) code_hist[ck]++;
            if (ck == 0) approve_per_expert[k]++;
        }
    }
    printf("\n[correctness] exhaustive 65536 states x 32 experts\n");
    printf("  mismatching states: %llu  (mask %llu, codes %llu, consensus %llu, decode %llu)\n",
           (unsigned long long)exh_fail, (unsigned long long)exh_m, (unsigned long long)exh_c,
           (unsigned long long)exh_cons, (unsigned long long)exh_dec);
    uint64_t tot = 65536ull * M;
    printf("  expert-decision mix: approve %.2f%%  deny %.2f%%  escalate %.2f%%\n",
           100.0 * code_hist[0] / tot, 100.0 * code_hist[1] / tot, 100.0 * code_hist[2] / tot);
    uint64_t amin = ~0ull, amax = 0;
    for (int k = 0; k < M; k++) {
        if (approve_per_expert[k] < amin) amin = approve_per_expert[k];
        if (approve_per_expert[k] > amax) amax = approve_per_expert[k];
    }
    printf("  per-expert approve count over 65536 states: min %llu max %llu (non-degenerate if neither is 0 or 65536)\n",
           (unsigned long long)amin, (unsigned long long)amax);

    // ---- 2. negative control: widen BAND in the AVX path only; must fail ----
    __m512i vBandBad = _mm512_set1_epi16(BAND + 1);
    uint64_t ctrl_fail = 0;
    for (uint32_t s = 0; s < 65536; s++) {
        uint32_t rm; uint64_t rc; uint8_t rcons;
        ref_state((uint16_t)s, &rm, &rc, &rcons);
        uint32_t am; uint64_t ac;
        avx_state((uint16_t)s, vA, vB, vC, vBandBad, &am, &ac);
        if (rc != ac) ctrl_fail++;
    }
    printf("  negative control (AVX band=%d): %llu mismatching states (must be > 0)\n",
           BAND + 1, (unsigned long long)ctrl_fail);

    // ---- 3. random stream: NRAND states, deterministic per index, parallel ----
    uint64_t rnd_fail = 0, rnd_m = 0, rnd_c = 0, rnd_cons = 0, rnd_dec = 0;
    double tr0 = omp_get_wtime();
    #pragma omp parallel for schedule(static) reduction(+:rnd_fail,rnd_m,rnd_c,rnd_cons,rnd_dec)
    for (long long i = 0; i < (long long)NRAND; i++) {
        uint16_t s = (uint16_t)(splitmix(0xC0FFEE00ull + (uint64_t)i) & 0xFFFF);
        int f = check_one(s, vA, vB, vC, vBand);
        if (f) rnd_fail++;
        if (f & 1) rnd_m++;
        if (f & 2) rnd_c++;
        if (f & 4) rnd_cons++;
        if (f & 8) rnd_dec++;
    }
    printf("\n[correctness] random stream %llu states (includes ref+AVX+decode, not timed)\n",
           (unsigned long long)NRAND);
    printf("  mismatching states: %llu  (mask %llu, codes %llu, consensus %llu, decode %llu)  time %.1f s\n",
           (unsigned long long)rnd_fail, (unsigned long long)rnd_m, (unsigned long long)rnd_c,
           (unsigned long long)rnd_cons, (unsigned long long)rnd_dec, omp_get_wtime() - tr0);

    // ---- 4. benchmark ----
    size_t n = NBENCH;
    uint16_t *in = aligned_alloc(64, n * sizeof(uint16_t));
    uint32_t *o32 = aligned_alloc(64, n * sizeof(uint32_t));
    uint64_t *o64 = aligned_alloc(64, n * sizeof(uint64_t));
    uint8_t  *o8  = aligned_alloc(64, n);
    for (size_t i = 0; i < n; i++) in[i] = (uint16_t)(splitmix(0xBEEF0000ull + i) & 0xFFFF);

    static const char *names[5] = {
        "u32 mask out      (2 B in + 4 B out)",
        "u64 2-bit codes   (2 B in + 8 B out)",
        "u64 codes+consens (2 B in + 9 B out)",
        "consensus count   (2 B in + 0 B out)",
        "copy baseline u64 (2 B in + 8 B out)"
    };
    static const int out_bytes[5] = {4, 8, 9, 0, 8};
    int threads[2] = {1, 4};
    printf("\n[bench] n=%zu rows per run, best of %d (median, worst in brackets), in-memory arrays\n", n, REPS);
    printf("%-38s %3s %12s %12s %12s %10s %10s %14s\n",
           "kernel", "thr", "rows/s", "expert-dec/s", "bytes/s", "B/row", "best ms", "spread(w/b)");
    for (int ti = 0; ti < 2; ti++) {
        int nt = threads[ti];
        for (int mode = 0; mode < 5; mode++) {
            uint64_t acc = 0;
            run_mode(mode, nt, in, o32, o64, o8, n, &acc); // warm-up
            double ts[REPS];
            for (int r = 0; r < REPS; r++) ts[r] = run_mode(mode, nt, in, o32, o64, o8, n, &acc);
            qsort(ts, REPS, sizeof(double), cmp_d);
            double best = ts[0], med = ts[REPS / 2], worst = ts[REPS - 1];
            double rows = (double)n / best;
            double bpr = 2.0 + out_bytes[mode];
            printf("%-38s %3d %12.4e %12.4e %12.4e %10.1f %10.2f  (%.2f/%.2f)\n",
                   names[mode], nt, rows, rows * M, rows * bpr, bpr, best * 1e3,
                   worst / best, med / best);
            if (mode == 3) printf("%-38s acc(sum of consensus)=%llu\n", "", (unsigned long long)acc);
        }
    }

    // checksum so the stores are not dead code
    uint64_t cs = 0;
    for (size_t i = 0; i < n; i++) cs += o32[i] + o64[i] + o8[i];
    printf("\nchecksum(last run outputs)=%llu\n", (unsigned long long)cs);

    free(in); free(o32); free(o64); free(o8);
    return 0;
}
