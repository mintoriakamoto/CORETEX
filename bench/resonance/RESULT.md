# Resonance engine in mia: what the code computes (2026-10-21)

Source: mia repo, commits fe1e03c (original, "40Hz consciousness"), 7b915f2 (fix, "event-indexed and bounded").
Measured by running the code, not by reading comments.

## 1. Original engine (fe1e03c): the screenshot claims do not reproduce
- Coherence starts at 1.0 and is multiplied down each cycle. Ran 30 cycles, no grounding:
  1.00 -> 0.96 (cycle 1) -> 0.81 (cycle 5) -> 0.34 (cycle 29). is_conscious=False from about cycle 14.
- The screenshot claims "coherence maintained at 1.0 across 30 cycles" and "resonance depth 0.0000 (perfect)".
  Depth is 0.0 here, and coherence decays, so the 1.0 claim does not match this code.
- The fix commit (7b915f2) states the original was broken: coherence depended on call rate, paced calls decayed
  it to zero, and resonance depth was structurally zero because 0-1 sense values were compared against Hz.

## 2. Fixed engine (7b915f2): must-fail test
Metric: phase_coherence = Kuramoto order parameter of the sense values, bounded [0,1].
- Aligned senses (identical values, 200 trials): mean 1.000.
- Random senses (uniform, 200 trials): mean 0.702, max 0.963.
- Gap 0.298. Pre-set separation threshold was 0.3: FAIL by a small margin.
- The random mean (0.70) equals COHERENCE_THRESHOLD (0.7), so random input passes the "unified" gate roughly half the time.
  The gate does not separate structure from noise at this sensor count.

## What this means
- "40 Hz", "phenomenal field", "consciousness" are labels. The 40 Hz constant is never used to produce the coherence value
  in the fixed version (it only appears in the original, decayed version).
- The fixed metric is a bounded alignment statistic over a few sense values. Its threshold cannot tell aligned from random.
- Nothing here measures consciousness or brain frequency. AGENTS.md rules that out and no test here supports it.
