# Pre-registration: H10 (annealed soft-to-hard hardening), written before running

Hypothesis: ramping the forward blend from soft to hard over training (instead of switching
all at once with straight-through) removes the regression seen in H1.
Method: forward = (1-a)*soft + a*hard, a ramps linearly 0 -> 1 over the epochs; gradients
flow through the blend. The compiled network is still the hard tables.
Tasks: digits, breast cancer. Seeds 0-4. Same splits, epochs and budget as the soft baseline.
PASS: no per-seed regression vs the soft baseline on either task, zero mismatches,
unchanged table bytes, AND mean gain >= 1 point on at least one task.
FAIL: any per-seed regression, mismatch, or changed memory.
Reported as worst case and mean. Adult is excluded from this first test (slower);
it is run only if this passes.
