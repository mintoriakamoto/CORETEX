# Pre-registration: fan-in-16 exact network (2026-10-21)

Question: can a learned classifier be built so every neuron reads at most 16 binary inputs, with every neuron
verified exhaustively (its 2^16-entry table computed from its integer weights and checked against the integer
evaluator on all 65,536 input patterns), and what accuracy does the fan-in limit cost on digits?

Model: digits binarized (x >= 8), 64 inputs. Hidden layer 128 neurons, each reading a fixed random subset of 16
inputs (fan-in 16). Output 10 classes, each reading 16 hidden neurons (same fan-in limit). Hidden neuron:
threshold of an integer weighted sum over its 16 inputs (exact integers after quantization). Trained with
straight-through gradients, then quantized.
Baseline: dense float MLP-64 (sklearn) and dense integer H12-int already in demo/h12 (93.5% digits, 5 seeds).
Seeds 0-4, same 70/30 splits as demo/h12.

PASS (all three):
 1. every neuron's exhaustive table matches its integer evaluator on 65,536 patterns (0 mismatches, all neurons);
 2. the composed integer network matches the float-quantized network on the test set within 1% disagreement;
 3. held-out accuracy within 3 points of the dense float MLP, on the worst seed, averaged over 5 seeds.
FAIL on any. Reported either way. Claim is limited to verified composition and accuracy cost. Not a claim of intelligence.
Must-fail: corrupting one neuron's table must be detected by check 1.
