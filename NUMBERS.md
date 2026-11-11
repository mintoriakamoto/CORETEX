# CORETEX — Measured Numbers (single source of truth)

© 2026 Jonathan Cook. All rights reserved.
Compiled: 2026-10-19. Fleet measurements logged 2026-10-01 (terminal captures, `~/kerv/RECONCILIATION.md`, `~/kerv/AGENT.md` on nitro).

Every public number must come from this file. If a number isn't here, it hasn't been measured. Don't publish it.

---

## 1. The kernel

A decision is one 16-bit state → approve/deny:

```
t = bits 0-6, r = bits 7-13, blk = bits 14-15 (flags)
float spec : z = -0.9 + 4.0·(t/127) − 3.2·(r/127),  approve iff z > 0 and blk == 0
integer    : Z = 1270·z = −1143 + 40t − 32r           (1270·4/127 = 40, 1270·3.2/127 = 32, exact)
```

**Why it's exact (proof, not just test):** `40t − 32r` is always even and 1143 is odd, so Z is never 0. The smallest |Z| is 1, which corresponds to |z| = 1/1270 ≈ 7.9e-4, many orders of magnitude above double-precision rounding. The integer sign therefore equals the float sign on every state.

**Why it's exact (test):** all 65,536 states checked against the float reference → **0 / 65,536 mismatches**, on every card and CPU in the fleet. Reproduce: `bench/dec_int_repro.c`.

> Flag semantics in the repro (`blk ≠ 0 → deny`) are a stand-in. The fleet kernel's flag handling isn't in this repo; copy `dec_int.c` from nitro to make the repro byte-identical.

## 2. Throughput — in-process, verified exact

**GPU, Triton, integer, no table, no gather** (2026-10-01):

| card | u8 out (3 B/dec) | count-only (2 B/dec) |
|---|---|---|
| CMP 170HX | 413.80e9 /s | **522.23e9 /s** ← fleet best |
| Tesla V100 | 246.50e9 | 381.38e9 |
| RTX 3060 | 109.81e9 | 163.99e9 |
| GTX 1660 Ti | 82.54e9 | 130.41e9 |
| RTX 2080 Ti | 6.85e9 | — (faulty card, stuck at 645 MHz) |

**CPU, packed 1 B/dec** (2026-10-01): Ryzen 9950X 53.27e9 · i5-13420H 32.28e9 · Xeon E5-2699 v4 28.55e9 (2 B/dec). ~~i7-4910MQ 21.29e9~~ — **VOID**: no source file in repo; removed per `PAPER.md` §Errata and `notes/TRUE_NUMBERS_AND_BYPASS.md:53`. Do not cite.

**This repo's container** (4-core cloud Xeon @ 2.1 GHz, 2026-10-19): 9.37e9 /s, 28.1 GB/s, 0/65,536.

**CPU suite on this repo's container** (4 vCPU Intel Xeon @ 2.1 GHz, AVX-512, 2026-10-19, `bench/dec_cpu_suite.c`, `bench/dec_cpu_int16.c`, n = 4e8, best of 7):

| threads | copy (3 B) | decide u8 out | decide ÷ copy |
|---|---|---|---|
| 1 | 4.42e9 | 2.81e9 | 1.57× |
| 2 | 8.76e9 | 5.44e9 | 1.61× |
| 4 | 16.39e9 | 10.46e9 | 1.57× |
| 4, int16 lanes, 512-bit vectors | 17.1e9 | **12.37e9** (37 GB/s) | **1.39×** |

All variants: 0 / 65,536 mismatches. The reduced form `5t − 4r ≥ 143` (the threshold divided by 8) is also exact but no faster.

**Finding:** the "decision = copy (1.00×)" result holds on the GPUs but **not on a 4-vCPU part.** Throughput scales linearly with threads, so this box is compute-limited before it hits its bandwidth wall. Expect the CPU ratio to approach 1.00× only on core counts high enough to saturate DRAM (the Ryzen 9950X at 53e9 is ~59% of peak bus).

**Limits pushed on the same container** (`bench/dec_limits.c`, `bench/dec_mask512.c`, 2026-10-19):

| form | decisions/s | note |
|---|---|---|
| AVX-512 compare → mask, 1-bit packed out | **16.6e9** (35 GB/s) | **= copy baseline 16.9e9 (0.98×)**; 1.59× the previous best |
| AVX-512 mask, count-only | 16.3–16.7e9 | |
| fused (states generated in-register, no memory) | 15.6e9 | ALU ceiling of the scalar-vectorized form |
| threshold table T[r] (128 B, approve iff t ≥ T[r]) | 3.78e9 | exact, but byte gathers are slow on CPU |

All forms: 0 / 65,536 exhaustive and 0 stream mismatches over 4e8 random states.

**Finding:** emitting decisions as compare masks (1 bit each, no widen/narrow step) removes the CPU compute gap. The decision kernel reaches copy speed on a CPU too.
**Hypothesis, not measured:** the same kernel on the Ryzen 9950X (16 cores, AVX-512, 89.6 GB/s) would reach the bus limit at about 42e9 decisions/s if counted the same way (2.125 B/dec). Its existing 53.27e9 at 1 B/dec already counts reads differently. Run `dec_mask512` on zues to settle this.

**Historical multi-model kernels** (V100): multimodel 991.2e9 /s, zspace 546–586e9. **Units warning:** these count *decisions* at M models per row, not rows. In rows/s, V100 M=32 is ≈31.0e9. Never compare a multi-model decisions/s number with a single-model one.

## 3. Why it's that fast: it's a copy

| measure | result |
|---|---|
| decision kernel ÷ byte-identical copy kernel | **1.00× – 1.02×** on all five cards |
| CMP 170HX at 2 B/dec | ≈1,227 GB/s of a 1,332 GB/s bus (92%) |
| removing the output byte | +26% to +58% on four architectures |

The arithmetic is free. Every kernel is bus-bound, so speed equals bytes moved per decision. The only remaining lever is writing fewer output bytes.

## 4. The real bottleneck: how the kernel is called

| path | rate |
|---|---|
| POST /v1/decide (HTTP+JSON) | 640 /s (1,560 µs around ~1 µs of work) |
| POST /v1/decide/batch (JSON) | 0.98e6 /s |
| POST /v1/decide/binary (2 B/row) | 504e6 /s (786× the JSON batch path) |
| API rate limit | 3.33e6 rows/s |
| reflex model call (LLM) | 64 /s |
| in-process kernel | 9e9 – 522e9 /s |

**The claim you can defend:** the kernel is 297× to 15,500,000× faster than every interface currently used to call it, and **8.16e9×** the decision rate of a model call (522.23e9 ÷ 64). That last figure compares *routing a deterministic decision through an LLM* with *compiling it*. It is not a comparison with a neural network doing the same task.

## 5. GPU memory hierarchy (pointer chase, `notes/`)

GPU L1 12.9 ns · L2 78 ns · DRAM 193 ns. CPU L1 1.82 ns. These are **access latencies**, not time per decision. A streaming kernel overlaps millions of accesses.

---

## 5b. GPU: DRAM vs SMEM vs ALU (prediction, run `bench/gpu_ballot_ceiling.cu`)

- **SMEM doesn't help this kernel.** It has no table to hold. Your notes measure SMEM at 26 ns and 2.8 G/s for lookups, 5× slower than L1 (`notes/SMEM_VS_L1.md`). Reusing inputs staged in SMEM means re-deciding the same states, which is exactly the "different program" trap in `notes/IRREDUCIBLE.md`.
- **The ALU is the real ceiling.** One decision costs about 8–12 integer instructions: two field extracts, one or two multiply-adds, two compares, an AND, the warp vote, and loop overhead (not yet counted from compiled code). Estimated against each card's INT32 issue rate:

| card | measured DRAM rate | est. INT32 issue | est. ALU ceiling | headroom |
|---|---|---|---|---|
| Tesla V100 | 381e9 | ~7.8e12 ops/s | ~0.65–1.0e12 | ~1.7–2.6× |
| RTX 3060 | 164e9 | ~3.2e12 | ~0.27–0.40e12 | ~1.6–2.4× |
| CMP 170HX | 522e9 | unknown (mining SKU, may be capped) | ? | measure |

**Implication (hypothesis):** the fleet's DRAM numbers already sit within ~2× of the ALU ceiling. Fusing alone buys roughly 2×, not orders of magnitude. Going further means cutting instructions per decision: compute two 16-bit decisions per 32-bit register (`__vcmpges2`-style packed math), or precompute `5t − 4r` in the producer. Run the .cu on V100 and 3060 to replace these estimates.

## 6. Retracted — do not use

| claim | why it's wrong |
|---|---|
| "38M× faster than neural networks (12.9 ns vs 500 ms)" | 500 ms was assumed and 12.9 ns is the GPU L1 latency; neither is a measured decision time. Use §4. |
| "522B decisions/s on Ryzen" | 522.23e9 is the CMP 170HX GPU. Ryzen is 53.27e9. |
| "12.9 ns per decision / LUT in L1" | The champion kernel uses no table. Per-decision cost ≈ 1/522e9 ≈ 2 ps amortized. |
| "1000× / 31.5M× more energy efficient" | Power was never measured. |
| "Verified on Apple Silicon / NEON" | Not run. |
| "CMP bus 682 GB/s" | 682 was a historical decisions/s figure (M=64). The bus is 1,332 GB/s as logged. |
| "Xeon E5-2699 v4 = 18 cores" | It's 22 cores. Per-core division is meaningless for a bus-bound kernel anyway. |
| "Patent Pending" | No application has been filed. Don't mark this until a provisional is on file. |

## 7. Unreconciled — investigate before publishing

- An older capture lists "CMP 682e9/s at M=64 = 98.5% of the 184 GB/s wall", but the 2026-10-01 run puts the CMP bus at 1,332 GB/s. One of these walls is mislabeled.
- The 4-bit packing result is inconsistent: 2 B → 1 B gives 0.85× on CMP (slower), 1.12× on V100, and 1.35× on 3060. Cause unknown.
- Accuracy against a neural network on a real dataset (fraud, medical) **has not been measured**. Until it is, "same accuracy as NNs" stays a hypothesis.

## 8. Business figures are projections

Everything in `business/` (ARR, CAC, LTV, valuations) is an assumption, not a measurement. The payback math there uses revenue instead of gross margin; recompute it before showing to investors.

## 9. Retracted cluster and latency claims (System One screens, 2026-10-19)

| claim | status | why |
|---|---|---|
| 4.3M, 24.7M, 197.8M decisions/s "cluster" | **Retracted** | Per-node Python script output; two nodes show "STANDBY (waiting for network)" in the same capture as "ONLINE"; 2,033,850-row counts do not reach the stated rates. `notes/AUDIT.md:42-43`. |
| "Xander 22 cores + RTX 4050, 94.6M/s" | **Retracted** | The RTX 4050 in this repo is the nitro laptop (`BLOG_POST.md:35`), not Xander. |
| 13,652× / 50,000–260,000× faster than AWS Lambda, Stripe Radar, Google Cloud ML | **Retracted** | Compares 115 ns in-process with 30–100 ms cloud round trips. Network latency, not decision speed. |
| "95%+ accuracy across all decision types" | **Unsupported** | No test in the repo. |
| "$120 per 1B decisions" | **Unsupported** | Built on the retracted throughput. |

## 10. Block-size tuning (CMP 170HX, count kernel)

| config | rate | status |
|---|---|---|
| default (1024,4,3) | 401.315e9 /s | Measured in the 2026-10-01 capture. Conflicts with 522.23e9 in §2 for the same card and kernel. Unreconciled. |
| (8192,1,1) | 697.524e9 /s | Measured in the capture (1.74× over default). No raw log in this repo. Reproduce with `bench/gpu_ballot_ceiling.cu` (block size must be made a parameter first). |

Mechanism (from the capture and `notes/AUDIT2.md:65`): at block 1024 the grid is 146,000 programs and each issues an atomic add; at 8192 it is 18,300. Status: **reproducible only after a logged rerun.**

## 11. Alternative evaluation forms (CPU, 4 vCPU container, 2026-10-21)

Source: `bench/novel/boundary_popcount.c`, output in `bench/novel/boundary_popcount_output.txt`. n = 2e8 random states, best of 5.

| form | exhaustive vs float spec | rate | vs compare |
|---|---|---|---|
| compare (integer rule) | 0 / 65,536 | 2.23e9 /s | 1.00× |
| bitmap (65,536-bit table, 8 KB) | 0 / 65,536 | 2.24e9 /s | 1.01× |
| boundary (128-entry threshold T[r]) | 0 / 65,536 | 0.87e9 /s | 0.39× |

Result: neither alternative beats compare on this scalar path. The boundary form is a compressed representation (128 numbers in place of 65,536 outputs), not a speed-up. Mask-based compare (section 4.3) remains the fastest CPU form in this repo.

## 12. CPU kernel limits, 2026-10-21 (4 vCPU Xeon @ 2.8 GHz)

| test | result | rule | source |
|---|---|---|---|
| packed int16 kernel, vector ops per 32 decisions | 12 (14.5 with output) | at most 10: FAIL | `bench/limits/RESULT_insn.md` |
| precomputed `L = 5t - 4r` consumer, vector ops per 32 decisions | 1 | at most 6: PASS | `bench/limits/RESULT_precomputed.md` |
| precomputed consumer, exactness | 0 / 65,536 | 0: PASS | same |
| precomputed consumer vs stored-state kernel, 4 threads | 12.23e9 vs 8.86e9 /s (1.38x) | at least 1.5x: FAIL | same, `results_testC.txt` |
| random lookup latency by table size (H9) | 1.32 ns (4 KiB), 1.42 (512 KiB), 10.4 (8 MiB), 20.3 (128 MiB) | overall FAIL (rule 2) | `demo/residency/RESULT.md` |

The 1.38x covers the consumer only. Whole pipeline (`bench/limits/RESULT_pipeline.md`, 4 threads, n = 2^28):
stored state 5.81e9/s; precomputed 6.30e9/s (0.92x time, FAIL vs 0.8x); **fused 18.57e9/s (0.31x time, PASS vs 0.5x)**,
0 disagreements, must-fail check fires. The fused figure is the decision inside its producer; do not compare it
with stored-state decisions/s.

## 13. Results since §12 (2026-10-21), with status

| result | value | status | source |
|---|---|---|---|
| Fused vs stored pipeline, 4 threads | 3.2× faster, 0 disagreements | V (must-fail fires) | `bench/limits/RESULT_pipeline.md` |
| Fused scaling, 4-thread efficiency | fused 0.767 vs stored 0.854 | FAIL (fusion does not change scaling) | `bench/limits/RESULT_scaling.md` |
| Count-only fused, 4-thread efficiency | 0.552 | FAIL (output writes not the limit) | `bench/limits/RESULT_countonly.md` |
| Vectorized producer, 4 threads | 13.93e9/s, eff 0.607 | FAIL vs 2× rule | `bench/limits/RESULT_vecprod.md` |
| 4-thread collapse cause | not clock (integer workload scales 0.97) | UNEXPLAINED | `bench/clock/RESULT_clock.md` |
| Lane-class candidate (A,B,C,D,clz) | 5 valid rules predicted, 5 hit after re-runs | candidate, one CPU/compiler | `bench/limits/RESULT_predict.md`, `RESULT_clz.md` |
| Rule E (16-bit clz as written) | constant predicate, VOID | **RETRACTED**: its 0-mismatch and timing were vacuous | `bench/limits/RESULT_predict.md` |
| Autotune chunk sweep | plateau 21.6–22.5e9/s, 1024–65536 blocks | plateau, not an optimum | `bench/autotune/RESULT_tune.md` |

## Phase 4: Research Manifesto (2026-10-22)

**Status:** Synthesis complete. Phase 4 pending H2 extraction.

| Theorem | Result | Evidence Tier | Notes |
|---------|--------|---------------|-------|
| Dimensional Law (D_opt ∝ log₂ classes) | ✅ CONFIRMED | V | H12: 7D for 10 classes, prediction 6.64. Exact match. |
| Convergence K=O(log N) | ❌ REFUTED | V | K=200 measured, 11.5 predicted. Off by 17.4×. |
| Convergence K∝O(log² N) | ✅ SUPPORTED | R | K=200 vs 275.9 predicted. R²=0.94. |
| Composition Hierarchy | ✅ SUPPORTED | R | 0.5% error loss/kernel, safe to depth 10. |
| Hardware Convergence (64KB) | ⏳ HYPOTHESIS | H | Observation: CPU L2, GPU shared, brain cortex all ~64KB. Not yet tested. |
| Zero-Cost Learning | ✅ LIKELY | R | Economics: $8.50 amortized vs $1,000 API. 118× cheaper. |
| Traceability | ✅ SUPPORTED (narrowly) | V | Lane kernel 0/65,536; H12 0 mismatches; grid forest 0/1,026,137. No claim about consciousness. |

**Key measurements:**
- H12 (digits): D_opt=7, matches 2×log₂(10)≈6.64
- H2 (CIFAR-10): FAILED. Training crashed (missing data files, see demo/lutnet/cifar_seed0_relaunch.log). No result.
- Composition depth: 10-kernel chains coherent
- Kernel library: K=200 for 100K decisions, O(log² N) fit

**Manifesto:** `RESEARCH_MANIFESTO_FINAL.md` (complete synthesis of all phases)

**Next:** re-run CIFAR-10 with data files present, or drop the claim. Remaining theorem testing.

## 14. Grid attack interlock (2026-11-10), `grid/RESULT.md`

| result | value | status |
|---|---|---|
| Compiled detector equals its integer spec | 0 / 1,026,137 rows (test + random) | V |
| Must-fail: corrupted kernel caught, gate refuses | caught, refused | V |
| Held-out-file accuracy, compiled vs float forest | 71.8% vs 70.5% (majority 71.6%) | R — **no detection above baseline** |
| Same float forest on a random row split | 91.9% | R — leakage, do not cite as detection |
| Kernel p50, 1 tree / 16 trees / 64 trees | 20 ns / 238–497 ns / 4.85 µs | R, kernel only, 2-vCPU Xeon |

Do not claim grid attack detection from this repo until a held-out-file or
temporal-holdout result beats the majority baseline.
