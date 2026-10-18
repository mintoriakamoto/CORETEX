# SMEM is 5x SLOWER than L1 for your 64 KB LUT

You asked "but we also have a GPU LUT smem". We do — and I measured it against the
alternative. **Putting the 64 KB LUT in shared memory makes it five times slower.**

Same 64 KiB LUT, same random indices, same work. Persistent blocks so the LUT loads once per
block. Contended card, but both variants measured in the same run, so the ratio is sound.

| blocks | L1 (global, hot) | SMEM | SMEM / L1 |
|---:|---:|---:|---:|
| 160 | **14.07 G gather/s** | 2.82 | **0.201** |
| 320 | **14.21** | 2.45 | 0.173 |
| 1280 | **14.41** | 0.63 | 0.044 |

**L1 wins by 5x at best, and the gap widens as you add blocks.**

---

## Why L1 beats explicit SMEM here

1. **64 KiB already fits in L1.** `sharedMemPerMultiprocessor` = 100 KiB. The LUT is
   L1-resident after one pass, so you are already at L1 speed — with the hardware's own
   bank handling, which is better than a naive `s_lut[idx]`.
2. **SMEM random access has bank conflicts.** 32 banks, 64 KiB, uniform random indices —
   conflicts are unavoidable and serialise. L1 uses a different access path and handles the
   same pattern better.
3. **SMEM is per-block.** Every block needs its own copy. At 1280 blocks that is 80 MB of
   LUT loading, which is why throughput collapses to 0.63 G/s.

The 26.0 ns SMEM latency I measured earlier was the first sign. This is the throughput
consequence of it.

---

## What this kills

The advice in the transcript — *"load the 64KB LUT into `__shared__` memory and you'll jump
from 184 GB/s to 19,000 GB/s"* — is **wrong on this hardware**, and measurably so. Following
it makes the LUT 5x slower.

The reason the advice sounds right is that it is true for a *streamed* working set: SMEM is
excellent when you stage a tile you will reuse many times in a tiled loop (GEMM, stencils).
It is bad when you index it randomly, which is exactly what a LUT does.

**SMEM is a staging buffer, not a lookup table.**

---

## What actually holds the LUT

| placement | access | latency | dynamic indexing | verdict |
|---|---|---:|---|---|
| registers | ~0 | best | **impossible** | only for fixed unrolled state |
| **L1 (hot global)** | **12.9 ns** | **14.1 G/s** | **yes** | **correct choice** |
| SMEM | 26.0 ns | 2.8 G/s | yes | 5x slower — avoid |
| L2 | 78 ns | — | yes | for 64 KiB–24 MiB |
| DRAM | 193 ns | — | yes | for >24 MiB |

Registers are faster still but **cannot be dynamically indexed** — that is precisely why the
keccak/Threefish wins needed *named scalars* with fully unrolled code. A LUT by definition
needs dynamic indexing, so it cannot live in registers. **L1 is the fastest place a LUT can
actually be.**

---

## And it does not help mining

Separate question, same answer. A LUT cannot accelerate a proof-of-work hash:

- A hash maps n bits to n bits. Tabling it needs 2^n entries. Impossible.
- The break-even measurement: a gather only beats arithmetic above **2–4 dependent ALU ops**
  in L2, and never in DRAM (a row costs 0.204 ms whether it does 1 op or 64).
- keccak's chi is 2 ops — below break-even. DAG algorithms are DRAM-regime. Graph search is
  not hashing at all.

The mining wins already exist and they are **in registers, not SMEM**:

| algorithm | gain | mechanism |
|---|---:|---|
| keccak (KarlsenHashV2, SHA3x) | **2.97x** | 25 named scalars, 0 B stack |
| BLAKE3 (Alephium) | **4.93x** | 16 named scalars, 0 B stack |
| SHA-256 (GRAM) | **1.033x** | already optimal — control case |

**Do not mix the two paths.** The LUT is for decisions. The register trick is for hashes.
SMEM helps neither.

---

## Bugs found measuring this

| # | bug | symptom |
|---|---|---|
| 9 | LUT reloaded per block | 16,384 blocks x 64 KiB = 1 GB of copying; SMEM looked 250x slower than it is |
| 10 | non-persistent grid | throughput collapsed with block count instead of staying flat |

Both produced plausible-looking "SMEM is terrible" numbers that were wrong for the wrong
reason. The fix was a persistent kernel; the real answer is still "SMEM loses", but by 5x,
not 250x.

---

## Reproduce

```
cd coretex/bench
/usr/local/cuda-12.6/bin/nvcc -O3 -arch=sm_89 -o /tmp/lsv lut_smem_vs_l1.cu && /tmp/lsv
# 160 blocks: L1 14.07 G/s, SMEM 2.82 G/s -> 0.201x
```

---

## The one line

**Keep the LUT in L1 by touching it normally. Do not copy it into shared memory** — that is
5x slower for random access, and the transcript that recommended it was reasoning from GEMM
staging, where SMEM genuinely wins, not from lookup tables.
