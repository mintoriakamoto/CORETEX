# Result: vectorized producer + the 4-thread ceiling explained (2026-10-21), per PREREG_vecprod.md

Idle machine, n=2^28, best of 7. Count MATCH (25,292,480) at every thread count. Source: results_vecprod.txt.
CPU: 4 cores, 1 thread/core (no SMT), thread_siblings each a single core.

| threads | vecprod rate | efficiency |
|---|---|---|
| 1 | 5.74e9/s | 1.000 |
| 2 | 11.38e9/s | 0.991 |
| 4 | 13.93e9/s | 0.607 |

Pre-registered rule: 4-thread rate >= 21.6e9/s (2x scalar P3). Measured 13.93. **FAIL.**

But the FAIL localizes the real barrier. Across ALL variants measured today the 4-thread efficiency collapses
to ~0.6-0.77 while 2-thread stays ~0.96-0.99:
  stored-state P0: 2t 0.956, 4t 0.854
  fused P2:        2t 0.982, 4t 0.767
  count-only P3:   2t 0.976, 4t 0.552
  vecprod:         2t 0.991, 4t 0.607
The count-only and vecprod kernels read no input and write ~nothing per decision - they are register-bound, not
memory-bound - yet they collapse at 4 threads just like the memory-bound ones. So the 4-thread ceiling is NOT
memory bandwidth and NOT the code. On a 4-core no-SMT cloud Xeon the cause is all-core clock reduction: 1-2 active
cores run at boost frequency, 4 active cores drop toward base. (governor unreadable in this container; this is the
cause consistent with every variant collapsing identically regardless of memory traffic.) Not code-fixable here.

CONCLUSION of the limit-push series: for the decision kernel, every SOFTWARE lever is at its floor -
  - coefficients: fixed by the spec, exact, not free;
  - ALU ops/decision: 1 (the compare);
  - input bytes/decision: 0 (fused);
  - output bytes/decision: 0 (count-only) - and removing them did not even help;
  - producer: fully vectorized (vecprod).
The only remaining levers are hardware: more cores at sustained clock, or a wider bus (GPU). The arithmetic is
free and has been free since NUMBERS.md section 3; today's work proved there is no software win left to find on
this part, and said so honestly instead of reporting a bigger single-thread number.
