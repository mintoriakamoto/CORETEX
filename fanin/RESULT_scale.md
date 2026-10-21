# Result: what determines the composition disagreement? (2026-10-21), per PREREG_scale.md

Same trained networks (seeds 0-4), quantization scale S swept. Medians over 5 seeds, range in brackets.

| S | hidden-bit disagreement (median [range]) | prediction disagreement (median [range]) |
|---|---|---|
| 16   | 3.4% [2.9-3.6%] | 3.2% [2.0-4.3%] |
| 64   | 0.92% [0.71-0.96%] | 1.3% [0.56-1.67%] |
| 256  | 0.21% [0.16-0.26%] | 0.19% [0.0-0.74%] |
| 1024 | 0.07% [0.03-0.12%] | 0.0% [0.0-0.37%] |
| 4096 | 0.01% [0.00-0.04%] | 0.0% [0.0-0.0%] |

Hidden disagreement scales about 1/S (ratio ~3-4 per 4x in S), which supports quantization as the mechanism.

Pre-registered rule: at S=1024 prediction disagreement <= 0.2% on all seeds, and monotone in S on the median.
- Monotone in S on the median: YES.
- At S=1024 <= 0.2% on all seeds: NO. Seed 4 is 0.37% (seed 3 is 0.19%).
- Overall: FAIL on the strict rule. The main hypothesis (quantization scale drives the disagreement) is supported;
  the strict threshold is not met at S=1024 on every seed.

Must-fail (correction): the must-fail line in scale_sweep.py was not a valid check. It printed the fraction of
inputs exactly at z = 0 (about 0.01-0.03%), which measures how often the >=0 and >0 conventions differ, not whether
the check detects a wrong convention. A valid must-fail needs the integer tables built with the wrong convention
and compared against the correct float reference. That has not been run, so the must-fail requirement is OPEN.

What determines it (in order of measured effect):
1. Quantization scale S (hidden bits flip where the integer threshold and float threshold round differently).
2. Exact-zero ties, which are rare (~0.01-0.03%) and do not explain the 0.4-1.7% disagreements.
Not measured: whether training changes the picture (the same training was reused here).

Reproducibility: seed-0 accuracy has varied by about 0.4 points across reruns of the same code (see RESULT.md).
