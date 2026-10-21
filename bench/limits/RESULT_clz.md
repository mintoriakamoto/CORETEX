# Result: valid leading-zero rule (2026-10-21), per PREREG_clz.md

Predicate P(s) = clz16(s) >= 3, i.e. s < 8192. Non-constant: True on exactly 8192 of 65,536 states (count = 8192).
Three runs, 4 threads, n = 2^28, best of 5:
- exact vs independent reference s<8192: 0 / 65,536 mismatches, every run.
- must-fail variant (s < 8193): 1 mismatch, every run. The check can fail.
- timed ratio vs byte copy: 1.095x, 1.122x, 1.070x -> COPY-CLASS (<1.3), every run.

Prediction (copy class): HIT, on all three runs.

Scope: one CPU, one compiler, one 16-bit predicate. This is the first valid leading-zero test; it replaces the
invalid rule E, which measured a constant. Result supports the candidate criterion (lane-expressible ops are near
copy speed) for a leading-zero predicate. Assembly was not inspected for this rule, so the mechanism is unexplained.
