# Result: predicted copy-speed class, five new rules (2026-10-21), per PREREG_predict.md

Exact: 0/65,536 mismatches for all five. Harness: 4 threads, n=2^28, best of 5, one run each.

| rule | predicted | measured ratio | class | verdict |
|---|---|---|---|---|
| A  xor-shift parity (lane) | copy | 1.067x | copy | HIT |
| B  (t*r) % 7 == 3 (lane)   | copy | 1.433x | slow | MISS |
| C  128-byte table gather   | slow | 2.758x | slow | HIT |
| D  min/max range (lane)    | copy | 1.175x | copy | HIT |
| E  16-bit clz              | slow | 0.648x | copy | MISS |

Score: 3/5. The criterion as stated FAILS (pre-registered rule: all five).

Why the two misses matter:
- B: I predicted modulo-by-constant is lane-expressible. Measured 1.43x. The 16-bit modulo probably does not
  vectorize with the compiler's code path. This is a compiler/instruction-selection fact, not an ISA impossibility.
  Single run, close to the 1.3 line; treat as a real miss but not yet a proven slow class.
- E: I predicted 16-bit clz has no lane form. It runs at 0.65x copy. The compiler widens to 32-bit lanes and uses
  AVX-512CD's per-lane leading-zero count. My assumption ("no 16-bit form") was wrong, because the widening is free
  inside the vector unit.
- The E ratio is below 1, so the copy baseline itself is the noisy term here; a decide faster than copy is a
  sign the baseline (byte-out) is memory-limited while the decide kept data in registers.

Correction to the criterion: "lane-expressible" depends on the op AND on what the compiler can widen or
vectorize, not on the op class alone. The predictions were written in advance, so the correction is a result.
Next: reproduce B and E across runs, and check the compiler's emitted instructions, before refining the criterion.

## Re-run and correction (2026-10-21)

Re-ran B and E three times each (results_predict_rerun.txt).
- B (% 7): 1.233, 1.234, 1.217 -> copy class (<1.3). The first run's 1.43x was noise near the threshold.
  The B prediction HOLDS on re-runs. Score becomes 4/5 on repeated runs.
- E (16-bit clz): 0.812, 0.577, 0.717 -> copy class, consistently. The prediction (slow) still misses.
  BUT E IS INVALID: its predicate is constant False over all 65,536 states (t|r <= 127 means the clz test never
  passes). The "0 mismatches" for E was vacuous (kernel and reference are the same constant expression).
  Its timing measures a constant loop, not a leading-zero decision. E is excluded from the criterion.
  Compiled assembly has no bsr/lzcnt/vplzcnt for E, consistent with the constant folding.
  Earlier explanation ("compiler widens to 32-bit lanes and uses vplzcnt") is WRONG: no vplzcnt appears.

Corrected status: the criterion's op-class test is 4 valid of 4 (A, B, C, D) after re-runs, with E removed.
This is one CPU and one compiler; it remains a candidate, not a law. A valid clz test needs a non-constant
predicate (for example clz of the full 16-bit state, s < 8192) and a new prediction written before timing.
