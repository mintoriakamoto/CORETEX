# Result: quantization-aware training (2026-10-21), per PREREG_qat.md

GATE: FAIL. Check (c), the must-fail, did not pass.

| seed | QAT int acc | MLP-64 | prediction disagreement | must-fail disagreement (one neuron bias flipped) |
|---|---|---|---|---|
| 0 | 91.85 | 93.15 | 0.00% | 1.11% |
| 1 | 91.30 | 92.78 | 0.00% | 0.56% |
| 2 | 91.67 | 91.85 | 0.00% | 0.19% |
| 3 | 91.11 | 94.44 | 0.00% | 0.00% |
| 4 | 92.96 | 93.52 | 0.00% | 0.00% |

- (a) disagreement <= 1% on all seeds: PASS (0.00% everywhere).
- (b) mean accuracy gap to MLP-64 within 3 points: PASS (mean -1.37 points).
- (c) must-fail disagreement > 1% on all seeds: FAIL (0.00-1.11%; zero on two seeds).

Interpretation:
- Training with the integer-rounded weights removes the float/integer gap measured on the post-hoc net (1.0-1.7%).
- BUT the zero is not yet trustworthy. The must-fail shows that corrupting one neuron's table often changes no test
  prediction, so the disagreement metric is too weak to see a single wrong table. A zero from a metric that could not
  have shown a failure is not evidence of exactness. Per the pre-registration, (a) is void.
- Next valid test: a must-fail that can detect a single corrupted table (e.g., corrupt every neuron's threshold, or
  test on the full 1797-sample digits set), pre-registered before rerunning.
