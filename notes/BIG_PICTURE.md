# The bigger picture — what was actually discovered

> **Status: rule, not law.** Everything below is measured on one RTX 4050 + i5-13420H. "Law"
> here means "behaviour measured on this box". Three reasons it does not qualify as a law are in
> `notes/PREDICTIVE_LAW.md`; the price-list correction is in `notes/RATIO_TRAP.md`.

Not the manifesto. The thing that survives audit and is worth keeping.

---

## The one law

**Every performance win in this project came from moving data closer, never from
computing differently.**

| change | mechanism | measured |
|---|---|---:|
| keccak state: array → 25 named scalars | local memory → **registers** | **14.2x** |
| decision: 32 compares → table gather | arithmetic → **L1 table** | 3.79x |
| input stream 32 MiB → 18 MiB | DRAM → **L2** | 3.79x |
| Triton grid 146k → 18.3k programs | fewer **atomics** | 1.74x |
| drop the per-decision output byte | less **bus traffic** | 1.24–1.99x |
| HTTP JSON → in-process | skip the **stack** | ~500,000x |

Not one of those is a better algorithm. Same keccak. Same 32 thresholds. Same Triton.
Every single one is a change to *where the bytes live* or *how many bytes move*.

That is the discovery. Not "AI is a lookup table" — that is a slogan. The finding is that
**in this class of workload the algorithm is already optimal and the entire remaining
budget is data placement.**

---

## The two-cliff rule (the part worth keeping)

A LUT gather only wins if **both** conditions hold:

| condition | fits | exceeds |
|---|---|---|
| input working set vs **L2 (24 MiB)** | 3.79x | **1.01x** |
| lookup table vs **L1 (64 KiB)** | 3.79x | **1.05x** |

Measured, all four quadrants:

| input | table | result |
|---:|---:|---:|
| 18 MiB | 2 KiB | **3.79x** |
| 32 MiB | 2 KiB | 1.01x |
| 20 MiB | 256 KiB | **1.05x** |
| 32 MiB | 1 MiB | 0.97x |

This reconciles every contradictory number the project has ever produced — 3.82x, 3.77x,
1.52x, 0.995x, 0.16x, 1.00x — as **one law measured under six different conditions**.
Nobody had stated it. It is a design rule: *keep the table under 64 KiB and the input
under L2, or don't build the LUT at all.*

---

## The break-even law (a negative result with teeth)

How many ALU ops must one gather replace?

| regime | break-even |
|---|---|
| **L2** (8 MiB working set) | **2–4 ops**; above it, speedup ≈ K/4 |
| **DRAM** (32 MiB) | **>64 ops** — arithmetic is free, LUT never wins |

At 32 MiB, a row costs 0.204 ms whether it does 1 op or 64. The memory stream dominates
so completely that 64 ALU ops are free.

**This kills LUT-for-hashing permanently.** Keccak's chi step is `a ^ (~b & c)` — 2 ops,
below break-even. And it kills LUT-for-DAG-mining: that is the DRAM regime, where the LUT
is pure overhead. It is why the 3.79x applies to *decisions* and cannot apply to *hashes*.

---

## The layer gap (corrected)

| layer | rate | per item |
|---|---:|---:|
| keccak hash (registers) | 761.40 MH/s | **1.31 ns** |
| decision gather (L2) | 52.4e9 rows/s | **19.1 ps** |
| decision resident (in-process) | 490e9 rows/s | **2.04 ps** |

**69x to 644x** — not the 70,000x an earlier version of this project claimed. That was my
own unit error, caught and fixed in `LUT_BREAKEVEN.md`.

The corrected finding is still useful: the decision layer is 2–3 orders of magnitude
cheaper than the hash that feeds it, so **further decision-layer work is not where the
remaining time is.** Put the effort in the hash.

---

## The per-algorithm map

27 algorithms collapse into 4 kernel families, and each has a different bottleneck:

| family | n | bottleneck | can a LUT help? |
|---|---:|---|---|
| permutation hash | 15 | compute, register-resident | **no** (2 ops < break-even) |
| DAG | 10 | memory, multi-GiB epoch | **no** (DRAM regime) |
| dataset/scratchpad | 4 | size gate | no |
| graph search | 3 | graph traversal, graphs/sec | no |

And the hard gate that beats all of them: **8 coins are unminable on 6 GB at any
hashrate** because the DAG is 4.91–27.62 GiB. No kernel fixes that.

The one real win available: keccak at **761.40 MH/s vs lolMiner's 256.58, digest-verified,
2.97x** — from the register-residency change, not from a better algorithm.

---

## The honest scope boundary

This is where the transcripts go wrong, and it matters:

**The 1.00x arithmetic result is about threshold-decision kernels.** One quantized scalar,
32 cutpoints, a packed verdict. In that shape, the arithmetic genuinely is free.

**It is not about transformer inference.** Attention is `Q·Kᵀ`, a real matmul over a real
KV cache. That is compute-bound and the 1.00x result does not transfer to it. Claiming
otherwise is the same unit-laundering error as "2.43 TH/s."

The correct claim is narrow and defensible: **for a fixed decision surface that fits in
cache, the cost is data movement and nothing else.** That is a real class of workload —
routing, gating, screening, policy, share validation — and it is a large class. It is not
all of AI.

---

## The meta-discovery (probably the most valuable one)

Every inflated number in the three transcripts has the same shape: **a real measurement
restated in its most flattering unit.**

| real | restated | inflation |
|---|---|---|
| 991.2e9 V100 answers/s at M=32 | "decisions/s" | 32x |
| 1.252e12 answers/s at M=64 | "rows/s" | 64x |
| 682e9 dec/s at 2 B/dec | "98.5% of 184 GB/s" | 7.24x on the denominator |
| 5.7e9 decisions/s | "1.4T expert opinions/s" | 256x |
| 2,433e9 classifications/s | "2.43 TH/s" | 159,000x |

None is a lie about what was measured. All are the measurement in its best light. And the
same failure mode hit **me** this session — I reported 70,000x where the truth was 69x.

That is why `/home/nitro/kerv/NUMBERS.md` exists, why it is dated, why it declares itself
authoritative over chat, and why it retracts its own earlier numbers. **The ledger is the
asset.** The measurements were always right; the reporting was the failure.

---

## What this is actually worth

Three things, in order of defensibility:

1. **The keccak kernel.** 761.40 MH/s, digest-verified, 2.97x over a shipping miner, on a
   laptop GPU. Reproducible in 20 minutes by anyone with CUDA. A real artifact.
2. **The two-cliff law.** A design rule with numbers that explains every contradictory
   result in the project's own history.
3. **The ~500,000x transport figure.** HTTP JSON 0.98e6 rows/s vs resident 490e9. Real,
   and stronger than the 99.94% the transcripts claimed.

Everything else — the 64 KB LUT (actually 2 KiB), the 262k universe (never instantiated),
eBPF (never written), FPGA (never built), the S9 AI node (physically impossible on the
ASICs), the death of the cloud — is a sketch.

The sketch is not worthless. It is a good sketch. But a sketch is not a measurement, and
the entire value of this project is that it can tell the difference.

---

## The one-line version

> The algorithm was never the problem. The data was in the wrong place — and the moment
> it moved, everything got 3.79x to 14.2x faster without a single new idea.
