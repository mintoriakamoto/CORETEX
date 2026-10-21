# Pre-registration: H11 (genetic search over LUT network bits)

Written before running (2026-10-21), per AGENTS.md IV.

- Task: sklearn digits, binarized pixels (>=8), same train/test split as demo/bench_fix (test_size 0.3, stratified, random_state=seed). Seeds 0-4.
- Model: same architecture as the soft baseline: 64 -> 512 -> 256 -> 100 (10 classes x 10 bits), K=4 inputs per neuron.
- Genome: table bits (every neuron's 16-entry truth table) and each neuron's 4 input wires.
- Search: population 60, 400 generations, tournament selection (size 3), uniform crossover per neuron, bit-flip mutation (p=0.002 per table bit), rewire mutation (p=0.01 per input), elitism 2.
- Fitness: accuracy on a 20% validation slice of the training split. The test set is never used for selection.
- Reported: test accuracy of the best-on-validation genome, once per seed, plus scalar-vs-vector mismatches on sampled rows.
- Baseline: soft-trained LUT network, test accuracy from demo/bench_fix/results.jsonl (method "soft", digits).
- PASS: test accuracy >= soft baseline on all 5 seeds, mismatches 0, table bytes equal to baseline.
- FAIL: any seed below baseline, or any mismatch.
- Any result is reported as worst seed and mean. Failures are logged as failures.
