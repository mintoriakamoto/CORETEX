# Heterogeneous compute is worth 1.11×, and only at a 10% CPU share

> **Status: rule, not law.** Everything below is measured on one RTX 4050 + i5-13420H. "Law"
> here means "behaviour measured on this box". Three reasons it does not qualify as a law are in
> `notes/PREDICTIVE_LAW.md`; the price-list correction is in `notes/RATIO_TRAP.md`.

## The premise nobody measures

"Use the CPU and the GPU together." It is in every heterogeneous-computing paper and every
edge-AI pitch. The argument is that they have separate memory buses, so the bandwidths should
add: 163 GB/s of GDDR6 plus 27 GB/s of DDR is 190 GB/s.

`bench/hetero_split.cu` measures it. Fixed job of 512 MiB streamed, fraction `f` given to the
CPU, `1-f` to the GPU, both started at once, wall time = `max` of the two.

## The curve

Median of 7 runs, i5-13420H (12 threads) + RTX 4050:

| CPU share | wall time | effective GB/s | vs GPU only |
|---:|---:|---:|---:|
| **0%** | 3.283 ms | 163.53 | 1.00× |
| 5% | 3.125 ms | 171.82 | 1.05× |
| **10%** | **2.965 ms** | **181.07** | **1.11×** ← optimum |
| 15% | 3.834 ms | 140.01 | **0.86×** |
| 25% | 5.653 ms | 94.98 | 0.58× |
| 35% | 7.581 ms | 70.82 | 0.43× |
| 50% | 11.310 ms | 47.47 | **0.29×** |
| 100% | 19.708 ms | 27.24 | 0.17× |

**The maximum available win from using both units is 1.11×. A 50/50 split is 3.4× worse than
using the GPU alone.** The crossover is between 10% and 15%.

## The prediction, and how close it was

If the buses are independent and there is no contention, the optimum is where the two finish
together:

```
f* = Rc / (Rc + Rg) = 27.24 / (27.24 + 163.53) = 14.3%
speedup = 1 + Rc/Rg = 1.167x
```

Measured: optimum at **10%**, gain **1.11×**. The model is right about the shape and slightly
optimistic about the height — the CPU loses ~23% of its own bandwidth when the GPU is active
(measured separately: 27.6 → 21.3 GB/s), which drags the optimum left and down.

## The asymmetry

| direction | effect |
|---|---|
| GPU running, CPU streaming | CPU **27.6 → 21.3 GB/s (−23%)** |
| CPU streaming, GPU kernel | GPU **163.5 → 161.9 GB/s (−1%)** |

Contention is one-way. The CPU loses a quarter of its bandwidth to the GPU; the GPU loses
nothing to the CPU. The GPU at the time was at 32% utilisation, 2130 MHz, 48 °C, 11.9 W — so it
is not thermal and not power-limited.

## The rule

> **A split is worth the marginal rate of the slower unit, and only up to the point where its
> finish time equals the faster unit's. Past that point the slow unit sets the wall clock and the
> fast one idles.**

For this box that point is at **10% CPU, worth 1.11×**. Not 2×, not "the sum of the bandwidths."
Eleven percent, and only if you get the ratio exactly right. Get it wrong by 5 points in either
direction and you are slower than doing nothing.

## Why this is the same law as everything else in this repo

Splitting work across two units is a decomposition, and every decomposition in this project has
the same shape:

| decomposition | boundary cost | best case |
|---|---:|---:|
| split a stream across cache levels | the cliff | 14.98× |
| split a stream across two processes | 27.9× syscall | 1.14× (JSON) |
| split a stream across device and host | 8.8× DRAM | 5.5× (design) |
| **split a stream across CPU and GPU** | **scheduling, not data** | **1.11×** |

The first three pay a data-movement cost. The fourth pays nothing to move data — and still only
wins 11%, because the units are not equal and the slow one sets the clock.

**Equal units compose. Unequal units do not.** The GPU is 6.0× the CPU, so the CPU can only ever
contribute its share of the time, which is 1/6 of the work — and it has to be exactly 1/6, or the
fast unit waits.

## Bug #18, caught before publishing

The first version of this benchmark (`hetero_bw.cu`) reported concurrent throughput as
**19.73 GB/s**, which would have been a spectacular 8.3× loss. It was wrong: the concurrent phase
processed **two** buffers — one on the GPU, one on the CPU — and divided by **one** buffer's
bytes. The true combined rate was 37.6 GB/s, and the honest comparison is the fixed-job curve
above, not a throughput ratio.

The number that survived is the one that answers the question someone would actually ask: *how
long does my job take.* Throughput ratios across asymmetric units are the wrong metric and they
flatter whichever unit you measured last.

## Reproduce

```
cd coretex/bench
nvcc -O3 -arch=sm_89 -Xcompiler -fopenmp -o /tmp/hs hetero_split.cu
/tmp/hs 536870912 7
```

Check `guard.py status` and `uptime` first. The CPU side moves by 20% under external load.
