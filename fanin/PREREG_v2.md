# Pre-registration v2: per-input records, detectable must-fail, bounded zeros (2026-10-21)
Supersedes the must-fail of PREREG_qat.md (which could not fail).
(1) Per-input record for every test image: label, float and integer hidden bits, both scores, both predictions.
(2) Must-fail by corruption level: corrupt a fraction f of the 128 hidden tables (f = 1%, 5%, 10%, random neurons,
    fixed seed), measure prediction disagreement vs the uncorrupted integer net. PASS of the must-fail: disagreement
    is > 0 at f=5% on every seed (the detector can see a realistic corruption).
(3) Every zero is reported with the 95% upper bound 3/n (rule of three), n = test rows.
Gate on the QAT net: disagreement bounded below 1% (i.e. upper bound <= 1%) AND must-fail passes at f=5% on every seed.
