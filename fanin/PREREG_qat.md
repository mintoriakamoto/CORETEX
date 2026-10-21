# Pre-registration: quantization-aware training closes the composition gap (2026-10-21)
Hypothesis: training the fan-in network with its forward pass using the integer-rounded weights (scale S=64,
straight-through gradient) reduces hidden/prediction disagreement between float and integer forms to <= 1% on every seed.
Same architecture, masks, seeds 0-4, splits and epochs as fanin.py. Control: the existing post-hoc-quantized net.
PASS (all): (a) prediction disagreement <= 1.0% on all five seeds for the QAT net; (b) mean accuracy gap to dense MLP-64
within 3 points; (c) MUST-FAIL: flipping the sign of one neuron's integer bias (a wrong table) produces disagreement > 1%
on the held-out set (else the disagreement metric cannot detect a wrong table, and (a) is void).
FAIL on any. Reported per seed with median and range.
