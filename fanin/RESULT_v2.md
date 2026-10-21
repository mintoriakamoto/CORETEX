# Result v2 (2026-10-21), per PREREG_v2.md. GATE: PASS, with the detection limit stated.

Setup: QAT network, 5 seeds, 540 test rows each. Per-input records in v2_per_input.json (label, float and
integer hidden bits, both predictions) for every row.

| seed | int acc | MLP-64 | disagreements | 95% upper bound (3/n) | must-fail: 1% / 5% / 10% of neurons corrupted |
|---|---|---|---|---|---|
| 0 | 91.85 | 93.15 | 0/540 | 0.56% | 0.19% / 1.67% / 1.85% |
| 1 | 91.30 | 92.78 | 0/540 | 0.56% | 0.56% / 0.74% / 2.96% |
| 2 | 91.67 | 91.85 | 0/540 | 0.56% | 0.37% / 0.74% / 3.70% |
| 3 | 91.11 | 94.44 | 0/540 | 0.56% | 0.19% / 0.93% / 2.22% |
| 4 | 92.96 | 93.52 | 0/540 | 0.56% | 0.00% / 1.11% / 1.48% |

Gate (pre-registered): disagreement <= 1% on every seed: PASS (all 0/540, bound 0.56%).
Must-fail at 5% corruption detected on every seed (> 0): PASS, but the detector is weak: 5% of hidden neurons
changes only 0.7-1.7% of predictions. A 1% corruption is missed on seed 4.

What this supports:
- QAT net's integer and float forms disagree on no test row, bounded at <= 0.56% on this set.
- The bound holds only as well as the test set detects errors; with 5% corruption the detector sees ~1 in 100 rows.

What it does not support:
- Exactness. A bound of 0.56% on 540 rows is not exactness. Per-neuron table exhaustiveness (check 1) is separate and
  holds for the post-hoc net; it has not been rerun for the QAT net.
- The 1,797-image full-digits cross-validation (step 3's stronger version) is not done yet.

Reproducibility: training is not bitwise reproducible across runs (earlier seed-0 accuracy varied by 0.4 points).
