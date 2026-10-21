# Pre-registration: table state as a predictor of correctness (2026-10-21)

Question: does a LUT network's internal table state predict whether the network is correct on a held-out input?
This is a measurable property of the model. It makes no claim about consciousness.

Model: binary LUT network, 64 -> 512 -> 256 -> 100 (10 classes x 10 bits), K=4, soft-trained then hardened (as demo/lutnet), digits, seeds 0-4, 70/30 split.

State measure ("purity"): for each test input, walk its path through the hardened network. At each layer, take the
cell (table entry) addressed. Purity = the fraction of training inputs that reach the same final-layer cell
pattern as this input and share the same label (0 if no training input reaches it). Higher = the state is
better supported by training data.

Outcome: 1 if the network's prediction on the test input is correct, else 0.
Metric: AUROC of purity for predicting the outcome, per seed.
Baselines: (a) random score (expected AUROC 0.5); (b) the float MLP's max-softmax probability on the same inputs.
PASS: purity AUROC >= 0.65 on at least 4 of 5 seeds AND exceeds the random baseline on all 5 seeds.
FAIL: otherwise. Failures are logged as failures.
Reported: AUROC of purity, AUROC of MLP confidence, and the fraction of test inputs with zero support (purity undefined).
