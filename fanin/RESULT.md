# Result: fan-in-16 exact network (2026-10-21), per PREREG.md

Gate: PASS (all three checks), 5 seeds, digits, 70/30 splits.

| seed | fan-in int accuracy | dense MLP-64 | gap (pts) | table mismatches | int vs float disagreement |
|---|---|---|---|---|---|
| 0 | 92.22 | 93.15 | -0.93 | 0 / 8,388,608 | 0.0 |
| 1 | 93.52 | 92.78 | +0.74 | 0 / 8,388,608 | 0.0 |
| 2 | 91.48 | 91.85 | -0.37 | 0 / 8,388,608 | 0.0 |
| 3 | 91.67 | 94.44 | -2.77 | 0 / 8,388,608 | 0.0 |
| 4 | 91.85 | 93.52 | -1.67 | 0 / 8,388,608 | 0.0 |

Mean gap -1.0 pts; worst seed -2.77 pts.

Checks:
1. Exact tables: all 128 hidden neurons, 65,536 patterns each, 0 mismatches. PASS.
   Must-fail: a single flipped table entry is detected (1 mismatch). PASS.
2. Composition: integer network vs float-quantized network disagree on 0.0 of test rows. PASS.
3. Accuracy: mean within 3 points of dense MLP-64. PASS (mean -1.0 pts, worst seed -2.77).

Scope and caveats (stated, not hidden):
- Check 1 verifies that each table equals its own integer evaluator. It does not verify the training.
- Fan-in 16 and the 128-unit width were fixed before running; no tuning on results.
- Accuracy cost is real on some seeds (-2.77 worst). The pass rule was set in advance; the result is reported as-is.
- Only digits, one architecture, five seeds. Not a claim about other tasks.
- Network is not an AI claim. It is a learned classifier whose every table is exhaustively checked.

## CORRECTION (2026-10-21): check 2 was vacuous; the gate is now FAIL
The original check 2 compared the output layer's float and integer forms, but both used the same hidden bits
from the integer tables. It could not see a hidden-layer float/integer difference, so its "0.0 disagreement" was
meaningless. The corrected check (check2_corrected_run.py, check2_corrected.json) compares the float hidden layer
(z >= 0 with the float weights) against the integer tables:

| seed | hidden-bit disagreement | prediction disagreement | pre-registered limit | result |
|---|---|---|---|---|
| 0 | 0.79% | 1.48% | <= 1% | FAIL |
| 1 | 0.73% | 0.56% | <= 1% | PASS |
| 2 | 0.71% | 1.11% | <= 1% | FAIL |
| 3 | 0.94% | 1.48% | <= 1% | FAIL |
| 4 | 0.92% | 1.67% | <= 1% | FAIL |

Check 2 fails on 4 of 5 seeds. The disagreement comes from quantizing the hidden weights to integers (scale 64)
at the threshold. The original "exact composition" claim is withdrawn.

Reproducibility: the same code and seed gave seed-0 accuracy 0.9222 in the first run and 0.9185 in the rerun. Training
is not bitwise reproducible here, so these accuracies carry about 0.4 points of run-to-run uncertainty.

Corrected gate: check 1 (exact tables) PASS, must-fail PASS; check 2 FAIL; check 3 PASS (mean gap -1.0 points).
Overall: FAIL. The table-construction claim stands. The composition claim does not.
