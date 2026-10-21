# Pre-registration: H12 on Adult income (2026-10-21, before running)

Task: UCI Adult income (OpenML adult v2, 48,842 rows), one-hot binary features as in demo/bench_fix/lut_bench.py (numeric features in 8 quantile bins). Test 0.3, stratified, random_state=seed. Seeds 0-4.
Model: as H12 digits (binary inputs -> linear -> 64 hidden -> 3-level learned thresholds -> linear -> 2 classes), 60 epochs, Adam lr 0.01.
Baseline A: soft binary LUT on Adult, demo/bench_fix/results.jsonl (method "soft", task "adult"), same seeds.
Baselines reported: majority class, logistic regression, float MLP-64.
Reported: per-seed test accuracy, mean and worst seed; forward mismatches (must be 0).
PASS: H12 >= baseline A on every seed, mismatches 0.
FAIL: any seed below baseline A, or any mismatch.
Pass or fail is reported with the majority baseline; a result that beats the soft LUT but not the majority class is reported as not useful.
