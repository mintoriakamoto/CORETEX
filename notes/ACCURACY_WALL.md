# The wall nobody measured: the LUT is data-starved, not compute-starved

Five transcripts, dozens of pages, one measurement repeated: **throughput.** Not one of them
measures whether the decisions are **correct**.

Measured here. Table fixed at **262,144 cells = 64 KiB at 2-bit** — the project's own number.
Same task, same test set, only the training-set size varies.

| training rows | samples per cell | logistic regression | **LUT** | delta |
|---:|---:|---:|---:|---:|
| 10,000 | 0.04 | 0.688 | 0.539 | **-0.149** |
| 30,000 | 0.11 | 0.683 | 0.556 | -0.127 |
| 100,000 | 0.38 | 0.684 | 0.603 | **-0.081** |
| **300,000** | **1.14** | 0.683 | 0.694 | **+0.010** |
| 1,000,000 | 3.81 | 0.684 | 0.788 | +0.104 |
| 3,000,000 | 11.44 | 0.684 | **0.818** | **+0.133** |

## The crossover is one sample per cell

- **Below 1 sample/cell the LUT loses — badly.** At 0.04 it is 15 accuracy points *worse* than
  a 4-parameter logistic regression.
- **At ~1.1 samples/cell it draws level.**
- **Above ~4 samples/cell it wins**, and at 11 it wins by 13 points — because a table can
  represent a nonlinear boundary that logistic regression cannot.

## What that means for the actual project

The expert spec in the transcripts: **262,144 cells, fit on 100,000 live rows.**

That is **0.38 samples per cell.** By the table above, that configuration lands **8 accuracy
points below a trivial linear model.**

**The 64 KiB LUT as configured is data-starved.** It is not a compression of a model — it is a
nonparametric learner, and nonparametric learners need observations per cell.

To make 262,144 cells work you need roughly:

| samples/cell | training rows required |
|---:|---:|
| 1 (break-even) | **262,000** |
| 4 (clearly wins) | **1,050,000** |
| 10 (safe) | **2,620,000** |

## The second half of the wall: bits per feature

A table of 2^18 cells on `d` features gives **18/d bits per feature**:

| features | bits/feature | levels per feature |
|---:|---:|---:|
| 2 | 9.0 | 512 |
| 3 | 6.0 | 64 |
| **5** | **3.6** | **12** |
| 8 | 2.25 | 4 |

The expert in the transcripts uses **5 features**. That is **12 levels per feature.** Whether
that is enough is an empirical question nobody asked — and it is the one that decides if the
whole architecture works.

## Why this is the wall that matters

Every other wall in this project is a *throughput* wall, and throughput walls can be bought
around — better cache layout, fewer passes, registers instead of arrays. This one cannot.

> **A LUT's accuracy is set by (cells, samples per cell, bits per feature).** Those three are
> arithmetic, not engineering. You cannot optimise your way past them.

And the tradeoff is brutal and explicit:

- **More cells** → finer function, but needs proportionally more data
- **Fewer cells** → less data needed, but 12 levels per feature may be too coarse
- **More features** → fewer bits each, accuracy collapses

## What this says about the whole thesis

The transcripts claim: *"intelligence is a 64 KB static lookup table."*

Measured: **a 64 KiB table can beat a linear model by 13 points — if you feed it 3 million
labelled rows.** With 100k rows it is 8 points worse.

So the claim is half true and the half that is missing is the expensive half:

> **The LUT is cheap at inference time and expensive at collection time.** You moved the cost
> from compute to data acquisition. That is a real trade — not a free lunch.

For a domain where labelled data is scarce (most of them), the LUT loses. For a domain where
you can generate millions of labelled examples cheaply (synthetic tasks, games, simulation,
log replay), the LUT wins decisively.

## The test that should have been run first

Before any of the Triton tuning, the 1.74x grid config, the SMEM work, the u64 packing:

```
python3 coretex/bench/sample_wall.py
```

Two minutes, numpy only. It answers the only question that decides whether the rest is worth
doing: **do you have enough data per cell?**

---

## Bugs found writing this

| # | bug | symptom |
|---|---|---|
| 11 | train and test drew different ground truths | logistic regression scored 0.365 — nonsense, caught because LR cannot be that bad |

---

## The one line

**Every transcript measured how fast it can be wrong.** At 262,144 cells on 100k rows the
answer is *8 accuracy points worse than a linear model* — and the fix is 2.6 million labelled
rows, not a faster kernel.
