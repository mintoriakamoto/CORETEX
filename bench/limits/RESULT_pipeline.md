# Result: whole-pipeline test (2026-10-21 18:05 UTC), per PREREG_pipeline.md

Machine: Intel Xeon @ 2.80 GHz, 4 vCPU, idle (load avg 0.20 before, 0.42 after). 4 threads, n = 2^28, best of 7.
Source: bench/limits/results_pipeline.txt, bench/limits/pipeline.c.

| pipeline | time | rate | time vs P0 | disagreements vs P0 | rule | verdict |
|---|---|---|---|---|---|---|
| P0 stored state (producer writes state, packed consumer, byte out) | 0.046 s | 5.81e9/s | 1.000 | — | — | baseline |
| P1 precomputed (producer writes L, 1-op consumer, bit out) | 0.043 s | 6.30e9/s | 0.923 | 0 | <= 0.8 | **FAIL** |
| P2 fused (states made in registers, bit out, nothing stored) | 0.014 s | 18.57e9/s | 0.313 | 0 | <= 0.5 | **PASS** |

Must-fail check: P2 built with the threshold changed to 144 gives 1,588 disagreements on 2^22 rows, so the
agreement check can fail.

Reading:
- P1: the 1-instruction consumer saves little once the producer's extra work and the L store are counted (7.7%).
  The consumer-only 1.38x (Test C) does not carry over to the pipeline.
- P2: removing the stored intermediate is the large lever: 3.2x faster than P0 on this box. This measures the case
  where the decision runs inside the producer. It is labeled fused and must not be compared with the
  stored-state decisions/s figures in NUMBERS.md.
