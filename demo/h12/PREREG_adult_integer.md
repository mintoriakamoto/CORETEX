# Pre-registration: H12-adult-int (integerize the learned-threshold model on Adult), 2026-10-21

Question: does H12 on Adult income keep its accuracy when every operation is integer?
Method: same training as h12_adult.py (seeds 0-4, same splits, 60 epochs, batch 256). After training:
  - input-to-hidden weights, biases and thresholds to integers on one common scale S1 (127 / max magnitude),
  - hidden-to-output weights and bias to int8 on scale S2,
  - forward pass in pure int64 arithmetic.
Measured: integer test accuracy, float H12 test accuracy (same trained model), integer-vs-float prediction disagreements.
PASS: integer accuracy within 1 point of float H12 on every seed.
FAIL: any seed worse by more than 1 point. Failures are logged as failures.
Reference (not gated): float H12 is 81.3% mean per AGENTS.md H12-adult.
