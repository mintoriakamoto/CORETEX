# Pre-registration: vectorized producer (2026-10-21)

Finding from PREREG_countonly: the ceiling is the scalar per-lane loop filling each vector. Test: generate all
32 states per 512-bit vector with SIMD (vpmulld hash on two 16-lane 32-bit halves, xor-shift, pack to 32x16-bit),
then field-extract and compare entirely in vector registers. Fused, count-only (popcount reduction).

Correctness: total approval count must equal the independent CPU recount over src(i), exact.
Metric: 4-thread absolute rate, idle machine, n=2^28, best of 7.
PASS: vectorized-producer 4-thread rate >= 2x the scalar-producer P3 (10.81e9/s), i.e. >= 21.6e9/s.
FAIL: < 21.6e9/s. Reported either way. A pass confirms the scalar producer was the ceiling.
