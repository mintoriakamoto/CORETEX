# Pre-registration: H12 (learned multi-threshold hidden activations)

Written before running (2026-10-21), per AGENTS.md IV. Source method: 2610.21825, section VII.

Task: sklearn digits, binarized pixels (>=8), split as demo/bench_fix (test 0.3, stratified, random_state=seed). Seeds 0-4.

Model: 64 binary inputs -> linear -> hidden pre-activation z (64 units) -> k=3-level quantizer per unit with two learned thresholds t1<t2 and output levels {0,1,2} -> linear -> 10 classes.
Training: forward uses the hard quantizer; backward uses a sigmoid relaxation of each threshold comparison (sharpness alpha=10).
Baseline A: soft-trained binary LUT network, test accuracy from demo/bench_fix/results.jsonl (method "soft", digits), same seeds.
Baseline B: float ReLU MLP with 64 hidden units (sklearn), same splits.

Reported: test accuracy per seed, mean and worst seed; forward-pass mismatches between the training forward (hard) and an independent threshold-comparison evaluation on sampled test rows (must be 0).

PASS: k=3 learned-threshold model's test accuracy >= baseline A on every seed, mismatches = 0.
FAIL: any seed below baseline A, or any mismatch.
A pass against baseline A does not show it matches baseline B; that gap is reported either way.
Failures are logged as failures.
