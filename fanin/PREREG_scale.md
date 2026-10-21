# Pre-registration: what determines the composition disagreement? (2026-10-21)
Hypothesis: prediction disagreement between float hidden layer and integer tables is set by the quantization
scale S (weights and biases rounded to round(W*S)). Prediction: disagreement falls as S grows, roughly as 1/S,
and reaches ~0 at S >= 1024.
Rule: same trained networks (seeds 0-4, fixed training), S in {16, 64, 256, 1024, 4096}. Report median and range
over seeds (benchmark_design rule 4). PASS (hypothesis holds): disagreement at S=1024 <= 0.2% on all seeds and
decreases monotonically in S on the median. FAIL: otherwise. Must-fail: an intentionally wrong threshold convention
(>0 instead of >=0) must produce disagreement at every S.
