# Pre-registration: ternary output logits (2026-10-21)

Interpretation: each class score (logit) of the H12 digits model is quantized to three levels {-1, 0, +1}
using two thresholds per class fitted on the training split (not the test split). Prediction = argmax of
the ternary scores, with ties broken toward the lowest class index.
Baseline: float logits of the same H12 model (demo/h12/h12.py), seeds 0-4.
Reported: test accuracy float vs ternary per seed; the count of test rows where ternary argmax differs from float argmax.
PASS: ternary accuracy within 2 points of float on every seed.
FAIL: any seed worse than 2 points.
