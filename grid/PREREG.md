# Pre-registration: compiled grid-attack interlock (2026-11-10)

Written before any model in `grid/` was trained or timed. Results go in `grid/RESULT.md`
with the evidence tiers of `AGENTS.md`. Criteria are not edited after the run.

## Question

Can a detector for cyber attacks on a power transmission system be compiled to exact
integer code, gated so that it only acts on inputs it was verified for, and still
detect attacks on data it has not seen?

## Data

Mississippi State University / Oak Ridge National Laboratory power system attack
datasets (Morris, Adhikari, Pan, Borges, Beaver), via the mirror
`VictoKu1/IndustrialControlSystemCyberAttackDetectingCourse` at commit
`0e07bddd072b96c53dece691270002db5cb689ad` (`Class/multiclass/data1..15.csv`).
128 synchrophasor (PMU) and relay features from four relays (R1–R4), 37 scenarios.

Labels, from the scenario number in the `marker` column:

| scenarios | class |
|---|---|
| 1–6 | natural: short-circuit fault |
| 13–14 | natural: line maintenance |
| 41 | normal operation (no event) |
| 7–12 | attack: data injection (fault replay) |
| 15–20 | attack: remote tripping command injection |
| 21–30 | attack: relay setting change |
| 35–40 | attack: further attack scenarios in the dataset |

The scenario-to-family names for 7–30 follow the dataset documentation. The class
column (attack vs not) is checked against the dataset's own binary files, so the
grouping of 35–40 as attacks is from the data, not from us.

## Splits

1. **Held-out files.** Train on files 1–10, test on files 11–15. Random row splits are
   not used for headline numbers: neighbouring PMU samples are near-duplicates and a
   random split leaks.
2. **Unseen attack family.** For each attack family, train without any of its
   scenarios and measure how many of its rows are flagged as attack. This is the
   question an operator cares about: does it catch an attack type it was never shown.

## Models

- **Float baselines:** logistic regression (standardized) and a random forest on raw
  float features.
- **Compiled (CORETEX):** features quantized to 12-bit integers with ranges fitted on
  the training files only; a hard-vote forest of integer-threshold trees trained on
  those integers. The **spec** is a NumPy implementation of that integer forest. The
  **kernel** is generated C with integer compares and integer vote counts.
- **Gate:** the kernel acts only when (a) every feature is inside the training range
  and (b) the vote margin is at least a fixed threshold chosen on training files.
  Otherwise the row is escalated (to a slower model or a human).

## Criteria (fixed now)

| id | criterion | pass rule | tier if pass |
|---|---|---|---|
| A | Kernel equals spec | 0 mismatches on every test row and on 1,000,000 random in-range integer rows | V |
| B | Must-fail | one flipped threshold in the kernel is detected by verification, and the gate refuses to serve | V |
| C | Accuracy cost of compiling | compiled spec accuracy on held-out files within 2.0 points of the float random forest | R |
| D | Latency | single-thread, one-row-at-a-time p50 decision time under 1 µs on this CPU, kernel only | R |
| E | Gate value | accuracy on rows the gate lets through is higher than overall accuracy | R |
| F | Unseen family | exploratory; reported with no pass rule | R |

Not measured here, stated in advance: end-to-end latency from a live PMU or relay
(network, parsing, sampling), performance on any utility's real data, energy use, and
robustness to an attacker who knows the detector.
