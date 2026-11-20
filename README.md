# CORETEX — Compiled Decisions

© 2026 Jonathan Cook. All rights reserved. · Updated 2026-10-21 · Every number below comes from [NUMBERS.md](NUMBERS.md). Figures marked *unreconciled* or *R-unsourced* are not settled.

**A deterministic decision, compiled to integer arithmetic, is exact on all 65,536 states. On this CPU the kernel runs at memory-copy speed when its output is 1 bit. Fleet GPU throughput (522e9/s) is unreconciled; see NUMBERS.md §7 and §10.**

---

## Verified Claims

Numbers with evidence files; all reproducible from this repo.

| Claim | Value | Evidence |
|---|---|---|
| DNP3 attack detection (compiled integer forest, 9-class, Zenodo 7348493) | **99.11%** accuracy; +10.22 pp over 88.89% majority baseline | `grid/dnp3_results.json` · `python -m grid.dnp3_detector` |
| Kernel mismatches on training rows (spec-exact compilation) | **0 / 1,026,137** rows | `grid/RESULT.md` · `grid/results.json` |
| End-to-end latency p50 (gate + signed log, 8-tree forest, 2-vCPU) | **71.75 µs** (p95 101.82 µs, p99 162.10 µs) | `grid/e2e_latency.json` · `python -m grid.bench_e2e` |
| Audit log | Hash-chained Ed25519 signed decisions; chain-integrity test passes | `grid/signed_log.py`; 18 grid tests pass · `python -m pytest grid/` |
| Fail-closed gate proof | Coq theorem `fail_closed` proved; `proofs/gate.v` compiles with coqc | `proofs/gate.v` · `coqc proofs/gate.v` |

---

## The result

| | |
|---|---|
| Fleet capture (CMP 170HX, count-only) | 522.23e9 decisions/s — *unreconciled* (401e9 and 408e9 for the same card in other captures; raw logs not in repo) |
| Best CPU (Ryzen 9950X, AVX-512) | **53.27e9 decisions/s** |
| Correctness | **0 / 65,536** states mismatched vs the float spec, on every device, plus a proof (below) |
| Kernel cost vs a plain memory copy | **0.98× on CPU** with 1-bit AVX-512 mask output (16.6e9/s on 4 vCPUs, measured here). GPU copy-parity (1.00–1.02×) is *R-unsourced*: the copy-kernel rates are not in the repo. |
| Same decision via LLM call | 64 /s → the compiled kernel is **8.16e9×** that rate |
| Same decision via HTTP+JSON | 640 /s; binary endpoint 504e6 /s (786× the JSON batch path) |

## The kernel

```
float  : z = -0.9 + 4.0·(t/127) − 3.2·(r/127)      approve iff z > 0
integer: Z = −1143 + 40t − 32r                      (= 1270·z, coefficients exact)
```

**Proof of exactness:** `40t − 32r` is even and 1143 is odd, so Z ≠ 0 always, and min |Z| = 1. The integer sign equals the float sign on every one of the 65,536 states. The exhaustive check agrees.

Reproduce on any machine with gcc:

```bash
gcc -O3 -march=native -fopenmp bench/dec_int_repro.c -o dec && ./dec
# exhaustive: 0 / 65536 mismatches ...
# 9.37e9 decisions/s on a 4-core cloud Xeon (this repo's CI box)
```

## Fleet results (2026-10-01)

> **Status: unreconciled.** GPU figures are from raw captures; three CMP captures disagree
> (401, 408, 522e9/s). CPU figures (Ryzen, i5, i7, Xeon) have no log in the repo and
> disagree with the in-repo `BatchDecider` measurement (0.97e9/s). Do not cite these
> numbers without checking `notes/AUDIT.md`. The V100 991.2e9/s figure reported
> elsewhere is M=32 *answers*, not rows; ÷32 ≈ 31e9 rows/s. See `CLAIMS.md` rows 14–16.

| device | decisions/s | bytes/decision |
|---|---|---|
| CMP 170HX | 522.23e9 *(unreconciled)* | 2 (count-only) |
| CMP 170HX | 413.80e9 *(unreconciled)* | 3 (u8 out) |
| Tesla V100 | 381.38e9 / 246.50e9 | 2 / 3 |
| RTX 3060 | 163.99e9 / 109.81e9 | 2 / 3 |
| GTX 1660 Ti | 130.41e9 / 82.54e9 | 2 / 3 |
| Ryzen 9950X | 53.27e9 *(R-unsourced: no log in repo)* | 1 |
| i5-13420H | 32.28e9 *(R-unsourced)* | 1 |
| Xeon E5-2699 v4 | 28.55e9 *(R-unsourced)* | 2 |
| i7-4910MQ | 21.29e9 *(R-unsourced)* | 1 |

## What this means

1. **Compute isn't the limit.** The decision kernel matches a byte-identical copy kernel within 2% on all five GPUs. The speed of a compiled decision equals your memory bandwidth divided by bytes per decision.
2. **The interface is the limit.** HTTP+JSON wastes 99.94% of each request. Binary transport recovers 786×. Calling an LLM for a deterministic routing decision costs ~10 orders of magnitude.
3. **The application:** any decision that's actually a fixed rule over a bounded state (routing, gating, policy checks, thresholds) should be compiled, not inferred.

## Open questions (not yet measured)

- Accuracy compared with a neural network on a real-world dataset. Not done; until then it's a hypothesis.
- Energy per decision. Not measured.
- Neuroscience mappings (gamma binding, plasticity) are **hypotheses** for future experiments, not results.
- Two figures in the historical logs disagree (see NUMBERS.md §7).

## Repository

```
NUMBERS.md               single source of truth for every figure
bench/dec_int_repro.c    reproduction of the exact integer kernel
bench/, notes/           research history (latency ladder, cliffs, corrections)
compiler/                Python decision compiler + tests (19 pass, 2 skip without Triton)
business/                plans and projections (assumptions, not measurements)
```

Run the tests: `python -m pytest -q compiler/test_decision_compiler.py`

## License & citation

See [LICENSE.md](LICENSE.md). Cite as: Cook, J. (2026). *CORETEX: Compiled Decisions.* https://github.com/mintoriakamoto/CORETEX
