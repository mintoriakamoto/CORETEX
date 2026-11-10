# Result: compiled grid-attack interlock (2026-11-10), per PREREG.md

Data: MSU/ORNL power system attack datasets, 78,377 rows, 128 PMU/relay features,
37 scenarios. Train files 1–10, test files 11–15 (26,137 rows). Seed 0, one run.
CPU: 2-vCPU Intel Xeon @ 2.1 GHz (cloud container), gcc -O3 -march=native.
Raw output: `grid/results.json` (pre-registered), `grid/results_exploratory.json` (not).

## Pre-registered criteria

| id | criterion | measured | verdict | tier |
|---|---|---|---|---|
| A | kernel equals spec | 0 / 26,137 test rows and 0 / 1,000,000 random rows, binary and three-class | **PASS** | V |
| B | must-fail | one corrupted threshold → 7,291 (binary) and 26,137 (three-class) rows flagged; gate refused to serve both times | **PASS** | V |
| C | compiling costs ≤ 2.0 points vs float random forest | binary 71.8% vs 70.5%; three-class 73.0% vs 71.1% (compiled is not worse) | **PASS** | R |
| D | p50 decision < 1 µs (64 trees, depth 14) | 4.85 µs binary, 4.44 µs three-class (p99 19.9 / 15.0 µs) | **FAIL** | R |
| E | gate raises accuracy on served rows | served 78.7% vs 71.8% overall, but only 6.0% of rows served, and every served benign row was a false alarm | **PASS on the rule; no practical value** | R |
| F | unseen attack family (exploratory) | 76–83% of each held-out family flagged, with 61–75% false alarms on benign rows | no discrimination | R |

## The finding that matters: no model here detects attacks on held-out files

The test files are 71.6% attack. Every model lands at that level:

| model (binary, held-out files) | accuracy | false alarm rate |
|---|---|---|
| always say "attack" | 71.6% | 100% |
| compiled integer forest | 71.8% | 79.5% |
| float random forest, 200 trees | 70.5% | — |
| logistic regression | 71.9% | — |

Exploratory check: the same float random forest on a **random 70/30 row split**
scores **91.9%** (majority 71.0%). The 20-point gap is leakage: neighbouring PMU
samples from the same event land on both sides of a random split. Published accuracies
in the 90s on this dataset are typically from random splits and do not show
detection of anything the model has not effectively already seen.

**Conclusion (R):** compiling to exact integers costs nothing here, but there is
nothing to preserve. With per-sample features and file-level holdout, neither the
compiled kernel nor the float baselines detect these attacks. This is a feature and
data problem, not a compilation problem.

## Latency (exploratory, not pre-registered)

| forest | p50 | p99 | accuracy | exact vs spec |
|---|---|---|---|---|
| 1 tree, depth 6 | 20 ns | 257 ns | 70.4% | 0 mismatches |
| 4 trees, depth 8 | 54 ns | 238 ns | 71.6% | 0 |
| 16 trees, depth 8 | 238 ns | 919 ns | 71.9% | 0 |
| 16 trees, depth 12 | 497 ns | 1,706 ns | 72.0% | 0 |
| 64 trees, depth 14 (pre-registered) | 4,850 ns | 19,900 ns | 71.8% | 0 |

Times are kernel-only, one row at a time, timer overhead (~29 ns) subtracted. They
do not include sampling, network, or parsing. A PMU reports 30–60 times per second
(17–33 ms apart), so even the slowest kernel uses under 0.03% of the interval.
Speed is not the limit for this application; detection quality is.

## What this does establish

- **Verified compilation (V):** a trained multi-class detector with 172,306 nodes
  compiles to C that matches its integer spec on every one of 1,026,137 checked rows.
- **Fail-closed gate (V):** a single corrupted threshold is caught and the gate
  refuses to serve. Out-of-range inputs (8.3% of test rows) are escalated, not guessed.

## What to try next (hypotheses)

1. **Temporal features.** Attacks such as relay setting changes show up as sequences
   (a trip without a matching fault signature), not as single samples. Add windowed
   deltas and cross-relay consistency features. Test: held-out-file accuracy ≥ 80%
   with false alarms ≤ 20%.
2. **Snort and relay log fields.** The original dataset pairs PMU data with control-
   panel and relay logs; those are the channels where command injection is visible.
3. **A dataset with real temporal holdout** (e.g., later MSU gas-pipeline or
   water-system sets) to confirm the leakage pattern is general.
4. **Gate calibration.** At margin 64 (unanimous vote) the gate served only 6%. Pick
   the margin by false-alarm budget, not by served accuracy.

Not measured: end-to-end latency from live devices, any utility's real data, energy,
and robustness to an attacker who knows the detector.
