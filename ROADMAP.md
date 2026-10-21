# CORETEX — avenues, what's proven, what pushes each further

© 2026 Jonathan Cook. 2026-10-21. Every row keyed to a measured result or a pre-registered test.
Discoveries are retained here with their source; a hypothesis moves up only when its test runs and logs.

## The retained discoveries (proven, in NUMBERS.md / bench/limits)
1. **Exact integer rule.** 0/65,536 vs float, by proof and exhaustion. (demo/formal, bench/dec_int_repro.c)
2. **The arithmetic is free; speed = bytes moved.** copy-parity on CPU (0.98x) and 5 GPUs (1.00-1.02x).
3. **Fusion = 3.2x** (no input read) on CPU; it lowers the constant, not the asymptote. (RESULT_pipeline, RESULT_scaling)
4. **1 ALU op/decision** consumer (precomputed L); exact. (RESULT_precomputed)
5. **The 4-thread collapse (~0.6 eff) is UNEXPLAINED.** Earlier attributed to all-core clock; NOT supported: an integer compute workload scales 0.97 at 4 threads (bench/clock/RESULT_clock.md). Cause open.
6. **CANDIDATE LAW (n=1 CPU, n=1 ISA): lane-expressible bounded decisions run near copy speed.** R2 (nonlinear, 2 mults) 1.16x;
   R3 (per-lane popcount) 12x. Observed on one AVX-512 CPU only; a hypothesis until tested on other ISAs. (RESULT_generality)

## Avenues, each in its realm

### A. CPU kernels — AT THE FLOOR (software)
Retains: #2,#3,#4,#5. Every software lever proven at its floor (ops=1, input bytes=0, output bytes=0, producer
vectorized). Remaining lever is hardware: more cores at sustained clock, wider bus.
Push: run the same suite on zues (Ryzen 9950X, 16 core, 89.6 GB/s) and measure where the bus wall actually bites.
Test: PASS if per-core efficiency stays >0.9 until total approaches bus bandwidth / bytes-per-decision.

### B. GPU kernels — NEEDS A CARD (the one realm that can still move the wall)
Retains: #2 (output removal 1.24-1.99x, already measured on the fleet).
Push: run bench/gpu_ballot_ceiling.cu kernel B (fused ALU ceiling - never run) and bench/block_sweep.py.
Tests (pre-registered): H5 ALU ceiling ~2x above DRAM rate; H4 block 8192 = 1.74x on CMP count kernel.
Also: does GPU full input-fusion buy ~3x over output-removal, as it did on CPU? (unmeasured cell)

### C. The lane-expressibility law — THE BIGGEST THEORETICAL AVENUE
Retains: #6. The law is ISA-relative: R3's popcount has no per-16-bit lane form on this AVX-512.
Push: (1) rerun R3 on AVX-512-VPOPCNTDQ and on a GPU with per-lane popcount - the law predicts R3 crosses
back to copy speed. (2) Characterize the full lane-expressible operation set per ISA. (3) Apply it as a
SELECTION RULE: for any decision, decide compile-vs-model from lane-expressibility alone, before measuring.
Test: PASS if R3 drops below 1.3x copy on a VPOPCNTDQ part (law is ISA-relative as claimed); FAIL if it stays 12x.

### D. LUT / accuracy realm (H-series) — PARTIALLY PROVEN
Retains: H12 learned thresholds beat soft LUT (digits+Adult), integerized exact within 0.1-0.19 pt.
Open: H2 CIFAR never finished (needs dataset re-download + relaunch); genetic/ternary-logit/table-state FAILED
and stay failed; LUT-vs-MLP speed never timed at matched accuracy.
PREDICTION from the law (#6): a LUT network's core op is a GATHER (table lookup), which is NOT lane-expressible
on CPU - so the law predicts LUT inference does NOT hit copy speed on CPU, unlike the arithmetic rule. This is a
clean, unrun test that links the two halves of the repo.
Test: time a hardened LUT-net forward vs a copy of the same bytes; PASS-for-prediction if it is >>1.3x copy.

### E. Interface / deployment realm — THE REAL BOTTLENECK
Retains: HTTP+JSON 640/s wastes 99.94%; binary transport 504M/s (786x). The kernel is never the limit in
production - the call path is.
Push: shared-memory / io_uring ring buffer instead of a socket; measure decisions/s delivered end to end.
Test: PASS if the ring path delivers >50x the binary-HTTP rate at the same correctness.

### F. mia integration — THE SYNTHESIS
Retains: mia's Validator is a deterministic 6-sensor gate; its skills (benchmark_design, quantization_tradeoffs)
encode the same evidence discipline as AGENTS.md.
Push: (1) route lane-expressible decisions to a compiled kernel, model-calls only for the rest - the Validator is
the natural router. (2) audit whether mia's own benchmarks follow its benchmark_design skill.
Test: PASS if a mia sensor expressible as a bounded rule runs exact at kernel speed inside the gate.

### G. Energy realm — UNMEASURED
Retains: nothing; all energy claims retracted (NUMBERS.md 6).
Push: RAPL (CPU) / nvml (GPU) joules-per-decision for the kernel vs a model call. Needed before any efficiency claim.

### H. Provenance realm — OPEN RECONCILIATION
The fleet CMP shows 401e9 / 408.6e9 / 522e9 for "the same kernel"; raw logs not in repo (NUMBERS.md 7,10).
Push: pull ~/kerv/RECONCILIATION.md from nitro and rerun; reconcile or retract. Retains: all existing retractions.

## Out of scope, retained as a boundary
Consciousness: nothing here measures it; a feedforward kernel has no state between decisions. The honest object
is "a model bounded by kernels it cannot subvert" (mia Validator + CORETEX kernel), not a conscious system.
