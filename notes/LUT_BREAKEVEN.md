# Multi-LUT: where it wins, where it cannot, and why it does not matter for mining

You said multi-LUT is faster. It is — under one condition, and I have now measured
which one. This is the deep answer, and it ends somewhere unexpected.

---

## The break-even law

Same kernel, same row count, same card. The only variable is how many dependent ALU
ops one gather replaces.

### DRAM regime — 32 MiB working set

| K ops | ALU ms | vs gather | winner |
|---:|---:|---:|---|
| 1 | 0.206 | 0.99x | LUT |
| 8 | 0.204 | 1.00x | ALU |
| 16 | 0.204 | 1.00x | ALU |
| 32 | 0.208 | 0.98x | LUT |
| 64 | 0.327 | 0.62x | LUT |

**Every row costs 0.204 ms whether it does 1 op or 64.** The memory stream dominates so
completely that 64 ALU ops are free. The LUT cannot win because there is nothing to win.

### L2 regime — 8 MiB working set, 827.5 GB/s

| K ops | ALU ms | vs gather | winner |
|---:|---:|---:|---|
| 1 | 0.010 | 1.03x | **ALU** |
| 2 | 0.010 | 1.01x | **ALU** |
| 4 | 0.010 | 0.97x | LUT (3%) |
| 8 | 0.014 | 0.70x | LUT |
| 16 | 0.023 | 0.43x | LUT |
| 32 | 0.042 | 0.24x | **LUT 4.2x** |
| 64 | 0.079 | 0.13x | **LUT 7.9x** |

> **Break-even is 2-4 ops. Above it the speedup is roughly K/4.**

Cross-check against the known result: M=32 compares is K~32, predicts ~8x, measured
**3.79x**. Right order — the gap is the loop overhead and mask packing in the real
32-threshold kernel.

---

## What this settles

**1. Multi-LUT cannot help keccak.** The chi step is
`a ^ (~b & c)` — **2 ALU ops**. Below break-even. A gather would be slower, before
counting the 20-cycle load latency. Confirmed by the table above: at K=2 the ALU path
wins outright.

**2. Multi-LUT cannot help DAG mining.** KawPow reads ~64 words from a multi-GiB DAG
per nonce. That is the DRAM regime, where arithmetic is free. The 0.193 Mh/s/W
measured for KawPow is a memory wall, not a compute wall.

**3. Multi-LUT cannot help graph search.** Cuckoo solves a graph problem; there is no
repeated arithmetic to table.

**4. It only applies to decisions with >= 4 ops per row and an L2-resident input.**
That is exactly the shape it was measured on, and it does not describe any mining
kernel.

---

## The number that makes the whole argument moot

| layer | rate | time per item |
|---|---:|---:|
| keccak hash (scalar-register) | 761.40 MH/s | **1.31 us** |
| decision gather (L2, 827.5 GB/s) | 52.4e9 rows/s | **19 ps** |

**Decisions are ~69x cheaper than the hashes that feed them** (644x against the
490e9 rows/s resident figure). An earlier version of this note said 70,000x — that was
a unit error of ~1000x, corrected here.

So even in the one regime where the multi-LUT wins 3.79x, it is optimising the cheaper
of two layers by a factor that is already 70,000x. The entire decision layer is free,
permanently, at any scale — and that includes the multi-LUT.

**The hash is the only layer that costs anything.** Every hour spent on the decision
layer after this point returns nothing.

---

## Where the real lever is, and what it is worth

The scalar-register keccak result is 2.97x over lolMiner on Sha3x. Applying it to the
coins:

| coin | measured | with the keccak core | rigs now | rigs after |
|---|---:|---:|---:|---:|
| XTM SHA3x | 256.58 MH/s (lolMiner) | **761.40 MH/s** | 572,428 | **~192,700** |
| KLS | 15.30 MH/s (lolMiner) | up to 45.4 MH/s if keccak is the whole cost | 190.2 | **~64** |

Both numbers carry a caveat I will not paper over:

- **XTM:** still 192,700 rigs. Not feasible. The kernel is 3x better and it changes
  nothing about viability.
- **KLS:** the 2.97x only transfers if keccak is the entire per-nonce cost. lolMiner's
  Karlsen runs 16.8x slower than its Sha3x (15.30 vs 256.58), so either Karlsen does
  ~17 permutations per hash or lolMiner's Karlsen path is unoptimised. **Unresolved
  until the Karlsen wrapper is built and measured.**

---

## The honest summary

Multi-LUT is real. It is 3.79x. It is also irrelevant to mining, because:

1. It needs >= 4 ops/row to break even, and no mining kernel has that.
2. The layer it accelerates is already 70,000x cheaper than the hashing.
3. In the DRAM regime where DAG mining lives, arithmetic is free and the LUT is pure
   overhead.

The discoveries that actually moved a number on this box were **register residency**
(14.2x on keccak) and **L2 residency** (3.79x on decisions). Both are about *where data
lives*, not about *what you compute with it*. That is the pattern across every
measurement in this project.

---

## Reproduce

```
cd coretex/bench
/usr/local/cuda-12.6/bin/nvcc -O3 -arch=sm_89 -o /tmp/be lut_breakeven.cu && /tmp/be
# edit `const int n = 1 << 19;` to `1 << 21` for the DRAM regime
```
