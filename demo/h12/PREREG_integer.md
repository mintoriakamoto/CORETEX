# Pre-registration: H12-int (integerize the learned-threshold model), 2026-10-21

Question: does H12 keep its accuracy when every operation is integer, so the exactness argument applies?
Method: take the trained H12 digits model (seeds 0-4, same training as h12.py). Quantize
  - input-to-hidden weights and biases to int8 with one per-layer scale s1 (round to nearest),
  - thresholds t1,t2 to the same integer grid (so comparisons are integer),
  - hidden-to-output weights and bias to int8 with scale s2.
The integer model computes the hidden level as (Wq x + bq >= tq1) + (Wq x + bq >= tq2) in integers, then the output in integers.
Measured: test accuracy of the integer model; agreement between the integer model and the float model's hard forward on the test set; exact integer-vs-float disagreement count.
PASS: integer model accuracy within 1 point of the float H12 model on every seed.
FAIL: any seed worse by more than 1 point.
Failures are logged as failures.
