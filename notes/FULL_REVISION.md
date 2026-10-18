# Full revision: everything, verified or corrected

Every claim from the transcript, checked against a measurement taken on this box.
Verdict per line: **VERIFIED**, **WRONG**, or **UNSOURCED**.

---

# PART 1 — The hardware numbers

## SMEM bandwidth — the claim the whole thesis rests on

| claim | measured | verdict |
|---|---|---|
| "SMEM = ~19,000 GB/s" | **2,085 GB/s** conflict-free | **WRONG by 9x** |
| | **1,253 GB/s** random | **WRONG by 15x** |
| | theoretical max 32 banks x 4 B x 20 SM x 2.3 GHz = **5.9 TB/s** | even the ceiling is 3x lower |
| "SMEM latency ~20 ns" | **26.0 ns** (80.8 cycles) | close, slightly worse |
| "LUT in SMEM = 5-10x faster" | L1 **14.07 G gather/s** vs SMEM **2.82 G gather/s** | **WRONG — SMEM is 5x SLOWER** |

The 19 TB/s figure is an **H100-class L1 bandwidth**, not this hardware. The 4050 has 20 SMs
and 100 KiB SMEM each.

**Why SMEM loses for a LUT:** SMEM is 32 banks. A random lookup hits banks unevenly and
serialises. Conflict-free SMEM runs at 2.09 TB/s; the same SMEM serving a random LUT runs at
2.82 G gather/s. **The bank-conflict penalty is ~100x.** A LUT is the worst-case access
pattern for shared memory.

**SMEM is a staging buffer for tiled reuse (GEMM). It is not a lookup table.**

## The memory ladder — measured, both processors

| level | CPU (i5-13420H) | GPU (RTX 4050) |
|---|---:|---:|
| register | ~0 | ~0 |
| L1 | **1.82 ns** | **12.9 ns** |
| L2 | **5.1 ns** | **78 ns** |
| L3 | 20–95 ns | *none* |
| SMEM | — | 26.0 ns |
| DRAM | **110 ns** | **193 ns** |

**The CPU is faster than the GPU at every level.** The GPU wins on width (524,288 threads),
not speed. That is the single most important correction to the whole narrative: a GPU is not
a fast processor, it is a wide one.

## The transaction quantum — what the transcript never mentions

| measurement | value |
|---|---|
| memory transactions/s | **13.2e9** |
| bytes per transaction | **32** |
| L2 actual traffic | **422 GB/s** |
| 2-bit decision efficiency | **0.78%** |
| decisions per 32 B sector | **128** |

**Packing a decision into 2 bits instead of 8 saves nothing.** Both sit inside one 32-byte
transaction. What matters is how many decisions you fit in a sector — and 128 is the answer,
which is exactly what the M=128 config achieves.

**The win attributed to 2-bit packing was 128-way contiguity, not bit width.**

---

# PART 2 — Claims that are right

| claim | verdict |
|---|---|
| 262,144 states = 2^18 | **VERIFIED** (arithmetic) |
| 2-bit LUT = 64 KiB | **VERIFIED** (262,144 x 2 bits = 65,536 B) |
| 32 lanes x 2 bits = u64 | **VERIFIED** (arithmetic) |
| "arithmetic cost 1.00x" — copy vs decision | **VERIFIED** (1.00–1.02x measured) |
| output removal 1.24x–1.99x | **VERIFIED** |
| Triton grid tuning 1.74x | **VERIFIED** |
| 64 KiB fits in L1 (100 KiB) | **VERIFIED** (device query) |
| 64 KiB fits in CPU L2 | **VERIFIED** (L2 = 1.25 MiB/core) |
| bit-exact LUT vs compare | **VERIFIED** (our own keccak/Threefish work too) |

---

# PART 3 — Claims that are wrong or unsourced

| claim | problem |
|---|---|
| **i7-4910MQ = 21.29e9 dec/s** | **UNSOURCED** — no file on this machine contains 21.29. Only sourced CPU figure is **0.97e9 rows/s** |
| Ryzen 9950X = 53.27e9 | **UNSOURCED** — same, no file |
| Xeon E5-2699 v4 = 28.55e9 | **UNSOURCED** |
| "99.94% transport tax" | **WRONG framing** — real gap is **~500,000x**, and 99.94% compared one unbatched request to a GPU kernel |
| "2.43 TH/s" | **WRONG** — unit laundering of 2,433e9 answers/s; measured KLS hash is 15.30 MH/s |
| "64-byte cache line" | **WRONG for GPU** — sectors are **32 bytes** (measured) |
| "SMEM 19 TB/s" | **WRONG by 9-15x** |
| "LUT in SMEM = 5-10x faster" | **WRONG — 5x slower** |

---

# PART 4 — What the transcript misses entirely

These are the real results from this session, absent from all four transcripts:

| finding | measured |
|---|---|
| **Register residency 14–16x** | keccak 14.2x, Threefish 16.04x, all digest-verified |
| **The two-cliff law** | table must fit L1 (64 KiB), input must fit L2 (24 MiB) |
| **The third cliff** | kernel intermediates must fit L2 or every boundary pays DRAM |
| **Strata is 96.2% clean** | 887 of 922 kernels have zero stack frame |
| **A stack frame is not a win** | 384 B spill was worth 1.25x, not 14x — access frequency matters |
| **LUT cannot accelerate hashing** | break-even 2–4 ALU ops in L2; never in DRAM |
| **Measurement validity** | a miner at 100% invalidated two benchmarks; `guard.py` now enforces idle |

The biggest omission: **the real 14–16x win is registers, not SMEM, and it requires named
scalars with fully unrolled code — not a lookup table.** The transcript never mentions it.

---

# PART 5 — What to actually buy (corrected)

| transcript says | corrected |
|---|---|
| "Buy 7800X3D for 96 MB L3" | **Unnecessary.** A 64 KiB LUT fits in **L2 (1.25 MiB/core)** on the i5-13420H you already own. L3 buys nothing for this. |
| "Buy a CMP 170HX for SMEM" | Buy it for **HBM bandwidth** if you need it — not SMEM. SMEM is 5x slower than L1. |
| "128 GB RAM" | Correct to skip. 16–32 GB is plenty. |
| "MAP_HUGETLB for the LUT" | **Marginal** — a 64 KiB LUT is 16 pages of 4 KiB. TLB misses are not your bottleneck at that size. |
| "FPGA is the endgame" | Plausible but **unmeasured here** — and an FPGA LUT is a *logic* LUT, not a memory LUT. Different thing. |

**What actually matters for a 64 KiB LUT:** nothing you need to buy. Any CPU made in the last
decade holds it in L2. The win is in **layout and access pattern**, not hardware.

---

# PART 6 — The one law, corrected

The transcript's thesis is *"intelligence is a 64 KB lookup table, so the memory wall
disappears."* Half right.

> **Data must fit the level below the one you are using, or you pay the next level down.**

- Table must fit **L1 (64 KiB)** → 3.18x at 64 KiB, 1.05x at 256 KiB
- Input must fit **L2 (24 MiB)** → 3.79x inside, 1.00x outside
- Intermediate must fit **L2** → 14x boundary jump crossing it
- Decisions must be **contiguous 128 per 32-byte sector** → 0.78% → 100% efficiency

The LUT does not make the memory wall disappear. **It moves you to a different wall** — and
which wall you hit is decided by size, not by cleverness.

---

## The one line

Of the transcript's hardware claims, the central one (SMEM 19 TB/s, LUT-in-SMEM is faster) is
**wrong by 9–15x and backwards** — measured, SMEM is 5x slower than L1 for a random LUT. The
real wins are **register residency (14–16x, verified) and contiguity (128 decisions per
32-byte sector)**. And the CPU numbers that anchor the "old hardware is fast" story have **no
source file anywhere on this machine.**
