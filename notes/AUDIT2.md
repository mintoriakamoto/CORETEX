# Audit 2 — the longer transcript, and three errors that break the narrative

Companion to `AUDIT.md`. This covers the material in the 56k-token cut that the
21k-token cut did not contain: the SMEM "realization", the 262k state space, the S9
plan, and the mining/monetization sections.

Three errors here are structural — the conclusion is built on them.

---

## ERROR 1: "184 GB/s wall" is off by 7.24x, and it is the wrong chip's number

The transcript repeats "98.5% of the 184 GB/s wall" a dozen times and derives every
recommendation from it. Check the arithmetic:

| bus | at 2 B/dec, max rows/s |
|---|---:|
| transcript's 184 GB/s | **92.0e9** |
| CMP 170HX HBM2e, 1,332 GB/s | **666.0e9** |

The transcript pairs 184 GB/s with **682e9 dec/s**. At 2 B/dec that rate needs
**1,364 GB/s** of traffic. 1,364 / 184 = **7.4x** more than the stated bus.

So the figure cannot be the CMP's bandwidth. Where did it come from?

> `NUMBERS.md:71` — `| DRAM, 32 MiB | **188.1** |`

**188.1 GB/s is the RTX 4050's DRAM bandwidth.** The transcript took the 4050's number
and attributed it to the CMP's HBM. The user's own screenshot in the same transcript
says "1,332 GB/s bus" and "read 939 GB/s" — which is 70% of 1,332, not 98.5% of 184.

**What is actually true:** 682e9 dec/s at 2 B/dec = 1,364 GB/s ≈ 102% of the 1,332 GB/s
bus. The transcript got the *percentage* right (you are at the wall) and the
*denominator* wrong by 7.24x. The conclusion survives; the number does not.

This matters because "184 GB/s" implies 7x of headroom is available by moving tiers.
There is no 7x. You are genuinely at ~100% of a 1.33 TB/s bus, which is why more
bandwidth per byte — not a faster tier — is the only lever left.

---

## ERROR 2: "1.252 trillion rows/s" is physically impossible on one card

| claim | traffic needed | bus available | verdict |
|---|---:|---:|---|
| 1.252e12 **rows**/s at 2 B | **2,504 GB/s** | 1,332 GB/s | **1.88x over budget — impossible** |
| 1.252e12 **answers**/s at M=64 | 39.1 GB/s | 1,332 GB/s | fits easily |

And "108.2 quadrillion decisions/day" is the same number:
`108.2e15 / 86400 = 1.252e12/s`. Both are one claim, and both are **answers**, not rows.

`NUMBERS.md` already retracted both:
- "**~6 trillion/s fleet (7 GPUs)** — Projection. Not measured."
- "**108.2 quadrillion/day** — retracted … That is an HTTP rate. Per-day ≠ per-second."

---

## ERROR 3: "SMEM staging" is a misreading — it was atomics, and your own screenshot says so

The transcript's biggest "missed discovery" is that Triton `BLOCK=8192` "forced the data
into SMEM." That is not what happened, and the screenshot it cites says otherwise:

> "count is the only kernel that's config-sensitive, and it's the one using atomics.
> At BLOCK=1024 the grid is 146,000 programs → 146,000 atomic adds; at BLOCK=8192 it's
> 18,300 … **block size is the atomic budget**."

The 1.74x is **atomic contention**, measured. It is not cache tiering.

**Triton does not stage gathers into shared memory.** `tl.load` with computed indices
goes through L1/L2 to registers. Triton uses SMEM only for `tl.dot` operands and layout
conversions. A gather kernel has no SMEM staging to tune.

Consequence: the recommended next step — "write the Triton kernel that pins the LUT in
SMEM" — is not expressible in Triton. It needs CUDA `__shared__`, which means leaving
Triton for C++.

---

## Smaller errors in this cut

| claim | problem |
|---|---|
| "64 KB LUT fits in L1" | CPU L1 is 32–48 KB. It fits **L2**. (GPU SMEM on GA100 is 164 KB/SM, so it *does* fit there.) |
| "1.4 Trillion expert opinions/sec via AVX-512" | 5.7 GHz × 256 lanes = 1.46e12 **expert-ops**. ÷256 = 5.7e9 decisions/s = exactly the clock rate. One decision per cycle, 256 wide. Unit inflation of 256x. |
| "Xander 22 cores + GPU, 94.6M/sec; total 197.8M/sec" | `NUMBERS.md`: "Abandoned hash-vote stack … Off by orders of magnitude. Do not rebrand as Kerv." |
| "TCAM gives O(1) associative lookup" | TCAM is real but holds kilobits per chip at enormous power. Cannot hold 262k × 64-bit. Not applicable. |
| "FPGA: 10 trillion decisions/sec on 15 W" | No FPGA, no synthesis, no measurement. |
| "Antminer S9 → 189-core AI node" | No S9, no ARM benchmark, no cross-compile. Speculation. |
| "0.000001 J/decision, biological efficiency" | No power measurement at decision granularity. |
| "$800 rig obliterates a $30,000 H100" | No H100 was ever measured. |

---

## What actually survives this cut

Nothing new. The longer transcript adds volume, not evidence. The five real results
stand unchanged:

1. **1.00x arithmetic** — copy vs decision kernel cost the same.
2. **L2 residency law** — 24 MiB input working set (extended today to a two-cliff law
   with the 64 KiB table limit).
3. **Multi-LUT break-even** — 2–4 ops in L2; never in DRAM.
4. **Output removal 1.24–1.99x, atomic-grid tuning 1.74x** — both measured.
5. **Bit-exact determinism** — 65,536/65,536 rows agree.

And the one thing not in either transcript, because it did not exist yet:

6. **keccak-f1600 at 761.40 MH/s, digest-verified, 2.97x lolMiner** — 25 named scalars
   instead of an array. 0 bytes stack, 111 registers, **14.2x** over the array form.

---

## The pattern across both transcripts

Every inflated number has the same shape: **a real measurement, restated in a unit that
makes it look bigger.**

| real | restated as | inflation |
|---|---|---|
| 991.2e9 V100 answers/s at M=32 | "in-process decisions/s" | 32x |
| 682e9 dec/s at 2 B/dec | "98.5% of a 184 GB/s wall" | 7.24x on the denominator |
| 1.252e12 answers/s | "1.252 trillion rows/s" | 64x (M) |
| 5.7e9 decisions/s | "1.4 trillion expert opinions/s" | 256x (lanes) |
| 2,433e9 classifications/s | "2.43 TH/s" | 159,000x vs real hashrate |

None of these are lies about what was measured. All of them are the measurement
reported in the most flattering unit available. That is the thing to watch for, and it
is why `NUMBERS.md` exists.

---

## Bottom line

The longer transcript is the same work with more rhetoric. It contains **three
structural errors** (wrong bus figure, impossible rows/s, SMEM misreading), and the
genuinely new result of this week — 761 MH/s keccak, digest-verified — is in neither
transcript.
