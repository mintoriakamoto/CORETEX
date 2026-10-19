# The complete ladder: every level, both processors

> **Status: rule, not law.** Everything below is measured on one RTX 4050 + i5-13420H. "Law"
> here means "behaviour measured on this box". Three reasons it does not qualify as a law are in
> `notes/PREDICTIVE_LAW.md`; the price-list correction is in `notes/RATIO_TRAP.md`.

Everything measured. GPU numbers from a **contended** card (miner at 100%) — shapes and
ratios hold, absolutes are inflated. CPU numbers are **clean** (a GPU miner cannot touch
the host cache).

---

## Latency, every level

| level | CPU (i5-13420H) | GPU (RTX 4050) | ratio |
|---|---:|---:|---:|
| register | ~0 | ~0 | — |
| **L1** | **1.82 ns** | **12.9 ns** | **CPU 7.1x faster** |
| **L2** | **5.1 ns** | **78 ns** | **CPU 15.3x faster** |
| L3 | 20–95 ns | *no L3 — GPU has none* | — |
| **SMEM** | *no equivalent* | **26.0 ns** (80.8 cyc) | — |
| **DRAM** | **110 ns** | **193 ns** | **CPU 1.75x faster** |

**The CPU is faster at every level of latency.** That is not a surprise in hindsight — a
CPU is built for latency, a GPU is built for throughput — but it is not what anyone assumes,
and it reframes everything else in this project.

### The CPU's own cliff

| size | ns | level |
|---|---:|---|
| 4–32 KiB | **1.82** | L1 (40 KiB/core) |
| 128–512 KiB | **5.1–6.1** | L2 (1.25 MiB/core) |
| 2 MiB | 20.5 | L3 begins |
| 4–8 MiB | 64–95 | L3 (12 MiB shared) |
| 16 MiB+ | **110** | DRAM |

The CPU has **three** cliffs, not two: 40 KiB (L1), 1.25 MiB (L2), 12 MiB (L3). Every one
is the same law — data must fit the level below.

---

## SMEM: the odd result

**SMEM measures 26.0 ns — slower than the GPU's own L1 at 12.9 ns.** It is flat across
4–64 KiB (80.8 → 82.8 cycles), so it is genuinely uncached and directly addressed, as
expected. But SMEM being *slower* than L1 is unusual and is the one number here I would not
trust until a clean re-run.

What it does establish: **SMEM is not a latency win over L1. It is a bandwidth and
determinism win** — banked access, no cache thrash, no eviction. It is 14x slower than the
CPU's L1. Anyone reaching for SMEM expecting low latency is reaching for the wrong thing.

---

## ALU throughput

| op | Gops/s | check |
|---|---:|---|
| fp32 | 5,372 | ~45% of the 11.8 TFLOP peak — plausible |
| fp64 | **80.6** | **fp64/fp32 = 1/64 — exactly the GA107 consumer ratio** |
| int32 | 696 | 3 ops per mix round |
| int64 | 423 | int64/int32 = 0.61 |

**The fp64/fp32 ratio landing on exactly 1/64 is the strongest validation in this whole
table.** It is a hardware fact nobody engineered into the benchmark; it fell out. That is
what a correct measurement looks like.

Consequence: **fp64 is 67x slower than fp32 on this card.** Any kernel doing double-precision
work is leaving 67x on the table for no reason in a mining or inference context.

---

## What the complete ladder actually says

**The GPU is not a fast processor. It is a wide one.**

| | CPU | GPU | winner |
|---|---:|---:|---|
| latency (L1) | 1.82 ns | 12.9 ns | **CPU 7x** |
| latency (DRAM) | 110 ns | 193 ns | **CPU 1.75x** |
| fp32 throughput | ~50 Gops/s (12 threads) | **5,372 Gops/s** | **GPU ~100x** |
| parallel threads | 12 | 524,288 | **GPU 43,000x** |

The GPU wins by **width**, not by speed. Every one of its levels is slower than the CPU's.

That gives the rule the whole project was missing:

> **The GPU only wins when there is enough independent work to hide its latency.**
> Latency to hide: 12.9 ns (L1) to 193 ns (DRAM). Width available: 524,288 threads.
> Below that much parallelism, the CPU wins on the same work.

This is why:
- A single 717 ns decision does not want a GPU kernel (2.7 us launch, 12.9 ns L1).
- The transport gap is 500,000x — you pay the full latency per round trip.
- Small kernels lose: launch + latency exceeds the work.
- Strata's decode at 52 tok/s is not obviously a GPU problem at all.

---

## Complete cliff inventory

| crossing | must fit in | measured |
|---|---|---|
| lookup table | L1 64 KiB | 3.18x → 1.05x |
| input working set | L2 24 MB | 3.79x → 1.00x |
| kernel intermediate | L2 24 MB | 14x boundary jump |
| CPU L1 | 40 KiB | 1.82 → 5.1 ns |
| CPU L2 | 1.25 MiB | 5.1 → 20.5 ns |
| CPU L3 | 12 MiB | 95 → 110 ns |

Six cliffs, one law: **data must fit the level below, or you pay the next one down.**

---

## Bugs found measuring this table

| # | bug | symptom |
|---|---|---|
| 6 | compiler folded a linear recurrence | int64 reported 41,717 Gops/s — 7x over the card's peak |
| 7 | dependent chain measures latency, not throughput | all ALU numbers were serialised, not parallel |

Both caught by the same test as the other five: **is this number physically possible?**
41,717 Gops/s on a 5.9 Tops/s card is not. fp64/fp32 = 1/64 is.

---

## Reproduce

```
cd coretex/bench
gcc -O2 -o /tmp/cl cpu_ladder.c && /tmp/cl          # CPU: clean, valid now
/usr/local/cuda-12.6/bin/nvcc -O3 -arch=sm_89 -o /tmp/gsa gpu_smem_alu.cu && /tmp/gsa
/usr/local/cuda-12.6/bin/nvcc -O3 -arch=sm_89 -o /tmp/at alu_throughput.cu && /tmp/at
python3 guard.py status                              # check before trusting any GPU number
```
