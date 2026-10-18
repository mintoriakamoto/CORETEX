# The ceiling calculator: falsify an optimisation claim in ten seconds

## The idea

Every optimisation in this repo is the elimination of a boundary. The boundaries are finite.
Each has a measured price. So the maximum gain available to any system is the product of the
prices of the boundaries it crosses and could stop crossing.

That is a falsification oracle. Given a claim and the boundaries the claimed system crosses, it
says whether the claim is physically possible on the hardware described — before running anything.

`bench/ceiling.py` implements it. Every price in it traces to a benchmark in this repo.

## The inventory

| boundary | achievable gain if eliminated | measured in |
|---|---:|---|
| HTTP/1.1 + JSON over TCP loopback | **923×** | `ipc_ladder.c` S4/S0 |
| TCP loopback, binary | 750× | `ipc_ladder.c` S3/S0 |
| AF_UNIX socket | 348× | `ipc_ladder.c` S2/S0 |
| device round trip, default design | 49.2× | `zerocopy_cliff.cu` A |
| one syscall pair, isolated | 27.9× | `ipc_ladder.c` S2/S1 |
| GPU local memory → register | 14.98× | `PREDICTIVE_LAW.md` |
| cross-core cache line | 12.5× | `ipc_ladder.c` S1/S0 |
| device round trip, persistent kernel | 8.8× | `zerocopy_cliff.cu` C |
| CPU DRAM → L1, saturated | 7.75× | `cpu_cliff_ab.c` |
| GPU table L2 → L1 | 6.05× | `PREDICTIVE_LAW.md` |
| kernel fusion across L2 | 5.7× | `THIRD_CLIFF.md` |
| GPU input DRAM → L2 | 3.79× | `L2_CLIFF.md` |

Throughput ceilings: GPU DRAM **192 GB/s**, GPU L2 **4,460 GB/s**, GPU SMEM **2,090 GB/s**
(measured, not the 19 TB/s spec sheet), CPU DRAM **27.6 GB/s**.

## Verdicts on the claims from the transcripts

| claim | implied | verdict |
|---|---|---|
| **15,500,000×** faster than HTTP | — | **16,793× above the ceiling.** Not an exaggeration; a category error. |
| **2,433e9** decisions/s at 2 B/dec | 4,866 GB/s | **1.09× above the L2 ceiling.** Max honest: **2,230e9**. |
| **1.25e12** rows/s at 2 B/row | 2,500 GB/s | **13.02× above GPU DRAM.** |
| **19 TB/s** shared memory | 19,000 GB/s | **9.09× above measured SMEM (2,090 GB/s).** |
| 2,230e9 decisions/s at 2 B/dec | 4,460 GB/s | **POSSIBLE — 100.0% of the ceiling.** |

## What makes this useful rather than a debunking tool

It reports **how far off**, and the distance is diagnostic:

| distance from ceiling | diagnosis |
|---|---|
| ≤ 1.1× | **an arithmetic error** — a unit, a byte count, a cold start. Find it and the claim survives at 91%. |
| 2–15× | **a measurement error** — wrong buffer size, contended run, or counting a different unit (rows vs decisions). |
| > 100× | **a category error** — the number is not measuring what it says it measures. |

The 2,433e9 figure lands in the first bucket: it is 9% above the ceiling, which is exactly what a
2-byte-per-decision miscount looks like. The honest rate is 2,230e9 and the claim is defensible at
that number.

The 15,500,000× figure lands in the third: it is 16,793× above every boundary on the machine
combined. No arithmetic fixes it.

**That distinction is the product.** Most audit tools answer "is this right" and stop. This one
answers "is this wrong in a way that can be corrected, or is it measuring something else" — which
is the question a technical due-diligence call actually needs answered.

## The complete-system ceilings

| system | boundaries | ceiling |
|---|---|---:|
| one process, GPU, register-resident | reg, l1table, l2input | 344× |
| two processes over shared memory, GPU | shm, gpu_best | 110× |
| two processes over HTTP, GPU | http, gpu_best | 8,122× |
| **everything, worst to best** | http, gpu, reg, l1table | **4,115,608×** |

**The total dynamic range of a single machine is about 4.1 × 10⁶×** — from an HTTP call across a
device boundary into a spilled kernel, to an in-process register-resident loop with a 2 KiB table.

That is the hard ceiling. Any single-machine claim above it is impossible without new hardware.
Any claim above 10⁵× must name at least three of the boundaries above, because no single
elimination gets you past 923×.

## Use

```
cd coretex/bench
python3 ceiling.py --list
python3 ceiling.py --system http,gpu
python3 ceiling.py --check 15500000 --system http
python3 ceiling.py --throughput 2433e9 --bytes-per 2 --level gpu_l2_gbs
```

## The limit of the tool

It only knows boundaries that have been measured on **this** machine. A claim about an H100 is
checked against a 4050's prices, so it will understate what is possible there. The method
transfers; the table does not. Anyone using this on other hardware must re-measure the table
first — which is the same instruction as every other note in this repo.
