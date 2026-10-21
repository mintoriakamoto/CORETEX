# Result: fused count-only kernel (2026-10-21), per PREREG_countonly.md

Idle machine, n=2^28, best of 7. Correctness: count MATCH (25,292,480) vs independent CPU recount, all thread counts.
Source: bench/limits/results_countonly.txt.

| threads | P3 count-only | efficiency | (P2 fused-with-output, for reference) |
|---|---|---|---|
| 1 | 4.89e9/s | 1.000 | 5.17e9/s |
| 2 | 9.54e9/s | 0.976 | 10.15e9/s |
| 4 | 10.81e9/s | 0.552 | 15.87e9/s |

Pre-registered rule: P3 4-thread efficiency >= 0.90. Measured 0.552. **FAIL.**

Finding (the useful part): removing the per-decision output write did NOT help - P3 is SLOWER than P2 at every
thread count and scales far worse at 4 threads (0.55 vs 0.77). So the 4-thread barrier is NOT memory-output
contention. It is the scalar per-lane generation loop `for(j) buf[j]=enc(src(...))` that fills each 512-bit
vector 16-bit-at-a-time, plus the popcount reduction. That scalar fill is the real ceiling; it does not
vectorize and it saturates the core's integer issue ports before memory is the limit.

Consequence: the next real lever is a VECTORIZED producer (generate 32 states per vector with SIMD, not a
scalar loop), which is workload-specific - it only applies where the producer's math is itself vectorizable.
For the decision kernel alone (states already in memory), the stored-state and precomputed results stand:
the kernel is at the memory wall and the arithmetic is free.
