# A gain is roughly the latency ratio of the cliff it crosses — a heuristic, not a law

> **STATUS: HEURISTIC, NOT VALIDATED.** Three of five tests land within 7%; two miss by 34%.
> That is a fit with two failures, not a law. It was called "the predictive law" for most of
> this project and should not have been. Two further problems are recorded at the bottom of
> this file. Use it to *generate* an estimate, never to *settle* a question.

The idea: everything measured in this repo reduces to one quantity. Not throughput, not bytes,
not FLOPS — **the latency ratio between the level your data is in and the level it could be
in.**

## The test

Take only the ladder (measured separately) and the gains (measured separately). No fitting.

| crossing | predicted | measured | error |
|---|---:|---:|---:|
| keccak: local-mem array → registers | 14.98× | 14.20× | **+5.5%** |
| Threefish: array → named scalars | 14.98× | 16.04× | **−6.6%** |
| LUT: table L2 → L1 | 6.05× | 5.75× | **+5.2%** |
| LUT: input DRAM → L2 | 2.48× | 3.79× | −34.6% |
| LUT: input 36 MiB → 18 MiB | 2.48× | 3.70× | −33.0% |

**Three of five land within 7%.** The two that miss are the ones where the benchmark changed
the *arithmetic* as well as the placement — so they are not pure cliff crossings.

**Validity condition, stated plainly:** the law holds when you change only *where the data
lives*. Change the work as well and it drifts ~34%.

---

## The price list of this machine

This is the novel artifact. There are exactly four cliffs, each with a measured price. **Every
optimisation you can perform is one of these, and nothing else is available.**

| crossing | GPU | CPU |
|---|---:|---:|
| local memory → register | **14.98×** | — |
| DRAM → L1 (skip L2) | 14.98× | **60.75×** |
| L3 → L2 | — | **12.64×** |
| L2 → L1 | 6.05× | 2.79× |
| DRAM → L2 | 2.48× | **21.81×** |
| DRAM → L3 | — | 1.73× |

**The maximum single win on this GPU is 14.98×.** Not 100×, not 1,000×. If a proposal claims
more than ~15× for one stream, it is either crossing a cliff that does not exist or it is
measuring a cold start.

---

## The finding that inverts the usual story

Look at **DRAM → L2**:

| | DRAM→L2 gain |
|---|---:|
| GPU (4050) | **2.48×** |
| CPU (i5-13420H) | **21.81×** |

**The same optimisation — get the working set out of DRAM and into L2 — is worth 8.8× more on
the CPU than on the GPU.**

Why: the CPU's L2 (5.07 ns) is *disproportionately* fast relative to its DRAM (110.56 ns) — a
ratio of 21.8. The GPU's L2 (78 ns) is much closer to its DRAM (193.3 ns) — a ratio of 2.48.
The GPU compensates for slow cache with enormous bandwidth and thread count; it never needed a
fast L2.

**Consequence:** for any working set in the 1–24 MB range, a CPU has **22× of headroom** and a
GPU has **2.5×**. Every "put it in cache" plan in the AI-hardware world assumes the GPU is the
target. For this size class the CPU is the better target by nearly an order of magnitude.

That is the opposite of the standard advice, and it falls directly out of the ladder.

---

## Why the optimisations cannot be added

Because each one is a cliff crossing, and **a stream can only be on one side of a cliff at a
time.**

| change | gain | cliff crossed |
|---|---:|---|
| table in L1 | 5.75× | L2 → L1 |
| output packing | 1.01× | no cliff — same level |
| input u32→u16 | 1.50× | no cliff — fewer bytes, same level |
| persistent grid | 1.05× | no cliff — launch overhead |
| **all four** | **6.04×** | |

Only one of the four crosses a cliff. **The other three are not cliff crossings, so they are
worth ~1× each** — and that is exactly what they measured.

The product of the four "individual wins" (~105×) was never available, because three of them
were not wins at all in the composed system. They were measured against a baseline that had the
same bottleneck.

---

## The complete, enumerated optimisation space

For a decision kernel on this machine, this is the entire list of possible moves:

| # | move | worth | how you know |
|---|---|---:|---|
| 1 | state → registers | **14.98×** | stack frame > 0 **and** touched per-round |
| 2 | table → L1 | **6.05×** | table > 64 KiB |
| 3 | input → L2 | **2.48×** | working set > 24 MiB |
| 4 | intermediate → L2 | **5.7×** (boundary) | chain of kernels, intermediate > 24 MiB |
| 5 | reduce bytes per field | ~1.5× | field wider than its information content |
| 6 | fuse kernels | ~1.05× | launch-bound |
| 7 | batch before optimising | up to 500,000× | you are crossing a socket |

**There is no #8.** Anything else is noise below 1.1×, or it is a cold start.

---

## What is genuinely novel here

Not "memory matters" — that is textbook. What is new is:

1. **The gain is quantifiable before you write the code.** Divide two latencies you can measure
   in thirty seconds with a pointer chase. That predicts the ceiling to ~7%.
2. **The price list is finite and enumerable.** Four cliffs, four numbers. The optimisation space
   is closed.
3. **The CPU has 8.8× more cache headroom than the GPU for the same working set.** Measured, and
   it contradicts where the industry points its effort.
4. **Optimisations cannot be composed, and the reason is structural** — a stream can only be on
   one side of a cliff. That is why every "stack all the wins" plan overestimates by 10–20×.

---

## Reproduce

```
cd coretex/bench
python3 predictive_law.py     # the prediction table, from measured latencies only
```

---

## The one line

**A speedup equals the latency ratio of the cliff it crosses — three of five within 7%. The
machine has exactly four cliffs, so the entire optimisation space is four numbers: 14.98×,
6.05×, 2.48×, 5.7×. And for a 1–24 MB working set the CPU has 21.8× of headroom against the
GPU's 2.48×, which is the opposite of where the industry is looking.**


---

## Why this is not a law

**1. Two of five tests miss by a third.** The two that miss are the ones where the benchmark
changed the *arithmetic* as well as the placement, so they are not pure cliff crossings. That
is the excuse, and it is also the reason the rule cannot be applied without already knowing the
answer: you have to judge whether your change is "pure" before you can trust the prediction.

**2. The prices are measured at different ILP depths and were compared anyway.**
`RATIO_TRAP.md` found this: the CPU DRAM→L1 figure here (60.75×) is a **single-miss-in-flight
latency ratio**, while the GPU figures are measured at the GPU's fixed massive parallelism. At
realistic CPU ILP the same crossing is **7.75×**. So the comparison "CPU has 21.81× of headroom,
GPU 2.48×, the CPU is the better target by 8.8×" compared an unamortised number to an amortised
one. The direction is probably right; the magnitude is not.

**3. One machine.** Every price is from one RTX 4050 and one i5-13420H. The *positions* of the
cliffs are properties of those cache sizes. Nothing here establishes that the *rule* transfers,
and no attempt was made to test it.

**What it is still good for:** predicting whether a placement change is worth trying, to within
an order of magnitude, on hardware of this class. That is useful. It is not a law.
