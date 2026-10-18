# Correction: bug #13, and the big picture it reveals

## The bug

The **first-measured variant absorbed the GPU clock ramp**. My benchmarks timed v0, then v1,
then v2 in that order, so v0 was always measured at idle clocks and everything after it at
boost.

| variant | cold (as published) | warm (corrected) |
|---|---:|---:|
| u32 input | **4.95** | **93.24** |
| u16 input | 110.11 | 137.51 |

u32 was penalised **16×**. Every "gain" measured against it was inflated by that factor.

Fix: warm **all** variants before timing **any**.

```cuda
for(int w=0; w<3; w++){ k32<<<g,blk>>>(...); k16<<<g,blk>>>(...); k10<<<g,blk>>>(...); }
cudaDeviceSynchronize();
```

---

## What I got wrong

I published **"input u32 → u16 = 4.08×"** and called the input "80% of the traffic, the missing
vector." Corrected:

| input | Gdec/s | gain (warm) | published (cold) |
|---|---:|---:|---:|
| u32 (4.00 B/dec) | 90.22 | 1.00× | — |
| u16 (2.00 B/dec) | 134.93 | **1.50×** | ~~4.08×~~ |
| u8 (1.00 B/dec) | 206.87 | 2.29× | ~~6.36×~~ |

**1.50×, not 4.08×.** The input is a real lever but a small one. The claim was inflated 2.7× by
a cold start.

The u8 case (2.29×) remains confounded — an 8-bit index only addresses 256 entries, so it also
has a 4× smaller table.

---

## What survived

The composition result, re-measured warm:

| version | Gdec/s | cumulative |
|---|---:|---:|
| **V0** u8 out, 256 KiB table, full grid | 24.41 | 1.00× |
| **V1** + packed output (0.25 B/dec) | 24.59 | **1.01×** |
| **V2** + table in L1 (2 KiB) | 140.27 | **5.75×** |
| **V3** + persistent grid | 147.47 | **6.04×** |

**Product of individual wins: ~105×. Measured: 6.04×. An 18× composition gap.**

And it is now *sharper* than before: **5.75 of the 6.04 total is one change.** Packing the output
is worth 1.01×. The grid is worth 1.05×. Everything except the cliff is noise.

---

## The big picture, with numbers that hold

| change | gain |
|---|---:|
| **table in L1** | **5.75×** |
| input u32 → u16 | 1.50× |
| persistent grid | 1.05× |
| output packing | 1.01× |
| **all four composed** | **6.04×** |

**One change is 95% of the total.** The other three, which are the ones every transcript lists
as headline wins, are worth 5% combined.

> **Performance is set by whether the working set fits the level below. Nothing else moves the
> number.**

That is the same law as every other measurement in this repo:

| cliff | gain if you fit | gain if you don't |
|---|---:|---:|
| table → L1 (64 KiB) | **5.75×** | 1.01× |
| input → L2 (24 MiB) | 3.79× | 1.00× |
| intermediate → L2 | 5.7× (boundary) | — |
| state → registers | **14–16×** | 1.0× |

**Four cliffs, one behaviour: binary.** You either fit or you pay. There is no gradient, and
there is no partial win — which is exactly why the optimisations cannot be added. Each one is a
cliff crossing, and once you have crossed it there is nothing left in that dimension.

---

## The honest ledger of this session's bugs

Thirteen, and **four of them produced numbers that looked better than the truth**:

| # | bug | effect |
|---|---|---|
| 9 | LUT reloaded per block | SMEM looked 250× slower than it is |
| 10 | non-persistent grid | throughput collapsed with block count |
| 12 | indices spanned only 2 KiB | the "big table" arm never touched it |
| **13** | **first variant absorbed the clock ramp** | **every gain inflated up to 16×** |

Bug 13 is the worst kind: it does not produce noise, it produces a **systematic, directional
error in the flattering direction**, and it affected three published claims.

The only thing that caught it was noticing that the same kernel measured 4.95 Gdec/s in one run
and 80 Gdec/s in another. **Disagreement between runs is a bug report.**

---

## Reproduce

```
cd coretex/bench
for f in bits_per_field input_width do_wins_compose; do
  nvcc -O3 -arch=sm_89 -o /tmp/$f $f.cu
done
python3 guard.py watch /tmp/do_wins_compose   # 5.75x from the cliff, 1.05x from everything else
```

---

## The one line

**The big picture is that there is no big picture beyond one binary question: does it fit.**
Table in L1 is 5.75×. Every other optimisation in the project, composed, is 1.05×. And the
4.08× input claim I published twenty minutes ago was a cold-start artefact — the real number is
1.50×.
