# Which numbers are true, and what "bypass all bottlenecks" actually means

Two questions, both answerable with what is already measured.

---

# PART 1 — Which numbers are true

There is a test, and it has three tiers. It is not "does it look reasonable" — it is
"did something independent confirm it".

## Tier 1 — VALIDATED (independent confirmation)

These are the numbers to build on. Each has a check that could have failed and did not.

| number | the independent check |
|---|---|
| keccak **761.40 MH/s** | digest matches `hashlib.sha3_256` on two vectors |
| SHA-256 **2236.57 MH/s** | digest matches `hashlib.sha256` |
| BLAKE3 **3064.94 MH/s** | matches the official empty-input vector |
| Threefish **16.04x** | array and scalar outputs **bit-exact** (`f288929a71d261b8`) |
| **fp64/fp32 = 1/64** | exactly the GA107 consumer-die ratio — a hardware fact nobody put in the benchmark |
| keccak **14.2x** | predicted **14.3x** from a *separate* DRAM/L1 latency measurement |
| CPU ladder **1.82 / 5.1 / 110 ns** | clean run, and the cliffs land on the real cache sizes (40 KiB L1d, 1.25 MiB L2, 12 MiB L3) |
| **L2 = 24 MiB** | device query; and the measured cliff sits exactly there |

**The two strongest are fp64/fp32 = 1/64 and keccak 14.2 vs 14.3 predicted.** Neither was
fitted. Both fell out of independent facts. That is what makes them trustworthy.

## Tier 2 — REPRODUCIBLE, but nothing independent confirms them

Plausible, stable to three decimals, physically possible. Not cross-checked.

- GPU L1 **12.9 ns**, L2 **78 ns**, DRAM **193 ns** (pointer chase)
- LUT speedups **1.52x / 3.79x / 3.18x / 1.05x** across table sizes
- unary LUT **1.45x / 1.53x / 1.64x / 2.08x** at depths 1/2/4/8
- lanecell **1.25x / 1.51x** (variants mutually bit-exact, so internally sound)
- fp32 **5,372 Gops/s**, int32 **696 Gops/s**, int64 **423 Gops/s**
- SMEM **26.0 ns** — *anomalous*: slower than the GPU's own L1. Re-run clean.

These are probably right. "Probably" is the honest word.

## Tier 3 — VOID

Measured, but wrong, and I know why.

| number | why it is void |
|---|---|
| int64 **41,717 Gops/s** | 7x over the card's 5.9 Tops/s peak — compiler folded the recurrence |
| kernel launch **2.7 us** | taken 6 s after the miner started |
| decode **12.87 tok/s** | same window |
| boundary cliff absolutes | same window |
| 2.43 TH/s, 1.252T rows/s, 21.29e9 | unit laundering / no source file (audited earlier) |

## The test that separates them

> **Could this number have failed?** If nothing could have contradicted it, it is not
> evidence. A digest match can fail. A hardware ratio can be wrong. A prediction can miss.
> A number that only "looks plausible" has already passed its only test.

Seven bugs this session were caught by exactly that. Two of them produced numbers that
looked *better* than the truth (56.84x and 150x). The ones that look good are the dangerous
ones.

---

# PART 2 — Can we bypass all bottlenecks?

## The measured capacities

`bench/device_caps.cu`, RTX 4050, 20 SMs:

| level | total on the card | latency |
|---|---:|---:|
| register file | **5.00 MiB** | ~0 |
| L1 / SMEM | **1.95 MiB** | 12.9 ns (L1) |
| L2 | **24 MiB** | 78 ns |
| DRAM | **5.64 GiB** | 193 ns |
| constant | 64 KiB | cached |

## The bypass threshold

**Yes — you can bypass every bottleneck, but only below a specific size.**

> Working set **≤ 1.95 MiB** → lives in L1/SMEM. Pays no DRAM, no L2.
> Working set **≤ 24 MiB** → lives in L2. Pays 78 ns, not 193.
> Working set **> 24 MiB** → DRAM decides. You do not get a vote.

Below 1.95 MiB the hierarchy effectively does not exist. That is the bypass.

## The evidence that the bypass works

Every large win in this project came from getting inside that threshold:

| kernel | working set | vs 1.95 MiB | gain |
|---|---:|---|---:|
| keccak (scalars) | **200 B** | 10,000x under | **14.2x** |
| decision LUT | **2 KiB** | 1,000x under | **3.79x** |
| unary LUT | **256 B** | 8,000x under | **2.08x** |
| Threefish | 64 B | 30,000x under | **16.04x** |

All four are microscopic. That is not a coincidence — it is the reason they worked.

## The evidence that it cannot be bypassed

| workload | size | over L2 by | verdict |
|---|---:|---:|---|
| phi-2 Q4_K_M weights | **1.66 GiB** | **69x** | DRAM-bound, no choice |
| KawPow DAG (epoch 242) | ~3 GiB | 128x | DRAM-bound |
| ETC DAG | 27.6 GiB | 1,180x | DRAM-bound |
| coin corpus | 241 GB | 10,000x | DRAM-bound |
| KV cache, long context | GBs | 100x+ | DRAM-bound |

## The honest conclusion

**The bypass exists, and it is 2 MiB wide.** Everything that fits inside it can be made to
pay nothing. Everything valuable is three to five orders of magnitude too big.

That is why:
- **Mining hash kernels can win** (state is 64–200 bytes) — 2.97x to 16x measured.
- **Decision engines can win** (tables are 256 B – 2 KiB) — 3.79x measured.
- **Model inference cannot** (weights are GiB) — it is DRAM-bound by construction, and no
  kernel trick changes that.
- **The DAG-based coins are hopeless** on 6 GB — not slow, structurally blocked.

The boundary is not a limitation of technique. It is arithmetic: 5.64 GiB of weights cannot
be made to fit in 24 MiB of L2.

## What is actually left to win

Not "bypass the hierarchy" — that is done wherever it is possible. What is left:

1. **Shrink working sets under 1.95 MiB.** Any algorithm whose state is currently 2–20 MiB
   is one refactor away from a 3–16x win. This is the only lever with that much range.
2. **Cut the number of passes over DRAM-resident data.** If weights must come from DRAM,
   read them once, not three times. Fusion, not faster kernels.
3. **Choose the CPU when the working set is small and the parallelism is low.** Measured:
   CPU L1 is 7x faster than GPU L1, CPU DRAM 1.75x faster. The GPU wins only on width.
4. **Stop optimising anything above 24 MiB.** Arithmetic is free there (1.00x measured) and
   the data movement is the entire cost.

---

## The one line

Some numbers are true — eight are independently validated and those are the ones to build
on. And yes, every bottleneck can be bypassed: the bypass is **1.95 MiB of L1**, every win
in this project came from getting under it, and nothing that matters is that small.
