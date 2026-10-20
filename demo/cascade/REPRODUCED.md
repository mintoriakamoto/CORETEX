# Cascade gate test

Run: `python3 demo/cascade/cascade.py` (writes results.json). Dataset: sklearn breast cancer (569 rows), stratified 70/30 split, fit/cal split inside the train part, test n=171.

- Cheap tier: 2 most-weighted features, 7-bit quantized, integer rule with Platt-calibrated confidence on the calibration split.
- Expensive tier: **stand-in** logistic regression on 30 float features. It is not an LLM. No LLM was available in this sandbox.
- Exactness: integer margin sign vs the same linear form in float over all 128×128 quantized states (0 mismatches). This checks the integer arithmetic only, not the fit.
- Single split, single seed. Treat the sweep as indicative, not a confidence interval.
