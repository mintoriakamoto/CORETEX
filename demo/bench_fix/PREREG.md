# Pre-registration: H1 (straight-through hardening)

Written before the sweep completes (2026-10-21), per AGENTS.md §IV.

- Tasks: digits, breast cancer, Adult income. Seeds 0–4 (same splits and budget for both methods).
- Hypothesis: ste compiled accuracy >= soft compiled accuracy on every task, paired by seed.
- PASS: for every task, the mean and the worst paired seed show no regression (ste >= soft per seed), zero scalar/vector mismatches, and unchanged table bytes.
- FAIL: any task where any seed regresses, or any mismatch, or changed memory.
- Reported as the worst case as well as the mean (AGENTS.md §IV).
- Note: this is a no-regression gate, not an improvement test. An improvement on Adult is reported separately as an improvement only if it clears the gate.
