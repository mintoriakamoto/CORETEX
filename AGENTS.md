# AGENTS.md — CORETEX research agent

*Veritas, non fama.* Truth, not fame. (Pliny the Elder's method: observe, record, cite, and state the limits of what was observed.)

© 2026 Jonathan Cook. Updated 2026-10-21.

---

## I. Praefatio: the rule

A claim enters this repository only with:
1. a **measurement** or **proof** that could have failed,
2. a **source** (file and line, or the named log),
3. an **evidence tier** (below), and
4. the **conditions** under which it holds (hardware, size, seed, dataset).

If a claim lacks any of these, it is a hypothesis and is filed under §V.

## II. De mensuris: evidence tiers

| tier | meaning | example |
|---|---|---|
| **V** validated | an independent check could have failed and did not | exhaustive check of the 16-bit rule, 0/65,536 |
| **R** reproducible | rerun gives the same value; no independent check | Adult compiled accuracy, seed 0 |
| **R-unsourced** | reported, but the raw log is not in the repo | GPU copy-parity figure |
| **X** void / retracted | measured in the wrong unit or the wrong program | 38M×, 2.43 TH/s, 1.252T rows/s |
| **H** hypothesis | proposed; no test yet | GPU ALU ceiling ~2× above DRAM |

Retractions are kept, not deleted. A retracted claim stays in `NUMBERS.md` with its reason.

## III. Historia naturalis: what the repo observes

1. **The rule.** `Z = −1143 + 40t − 32r`, approve iff `Z > 0` and flags are zero. Exact against its float form on all 65,536 states (**V**, `demo/formal/`).
2. **Copy parity on CPU.** The 1-bit AVX-512 mask kernel runs at 0.90–0.99× copy speed on a 4-vCPU Xeon, with ~10% run-to-run spread (**R**, `NUMBERS.md` §4.3).
3. **Copy parity on GPU.** Reported 1.00–1.02× on five cards; the copy-kernel rates are **not** in the repo (**R-unsourced**).
4. **Alternative forms.** Bitmap lookup equals compare (1.01×); boundary threshold is slower (0.39×). Exact, not faster (**R**, `NUMBERS.md` §11).
5. **Chunk size on CPU.** 256 to 8192 show no difference (2.2–2.4e9/s). GPU block size is untested here (**R**, `bench/novel/chunk_sweep_output.txt`).
6. **Trained LUT network, digits.** Three seeds: compiled 93.1 ± 1.6%, MLP 92.7 ± 0.9%. Exact on every seed (**R**, `demo/lutnet/`).
7. **Trained LUT network, Adult income.** Compiled 75.6% against a 76.1% majority baseline and 84.8% for logistic regression, one seed. The soft-trained network reached 83.7%, so the loss occurs at hardening (**R**, `demo/realtask/`).
8. **Ternary packing.** Five trits per byte, 1.6 bits per weight against a 1.585-bit bound, exact on all 243 codes (**V** for packing). Post-training ternarization of a digits MLP loses 10.7 points on average (**R**, failed H3).

## IV. Ordo experimentorum: how to test

- Pre-register the pass criterion before running (for example: "compiled accuracy within 1 point of the MLP on 5 seeds").
- Use the same seeds, splits and budget for every method.
- Report the worst case, not the best run.
- A correctness check must be able to fail. Test it with a deliberately wrong kernel before trusting it.
- Record hardware state (device, clocks, driver) next to every GPU number.
- Never compare decisions/s across different units (single-model decisions, rows, multi-model answers).

## V. Hypotheses (not claims)

| id | hypothesis | test that would decide it | status |
|---|---|---|---|
| H1 | Straight-through hardening removes the Adult loss without regressing digits or breast cancer | `demo/bench_fix/compare.py` gate, 5 seeds | **FAILED** (gate: digits 91.7→86.6, cancer 92.9→88.4, Adult 78.7→78.1; worst paired seed regresses on all three; `demo/bench_fix/gate_output.txt`) |
| H2 | Compiled LUT network matches an MLP on CIFAR-10 at equal budget | `demo/lutnet/cifar_lut.py`, seed 0 then 4 more | **RELAUNCHED 2026-10-21**: batch reduced 256→128, per-epoch logging added, 4-hour timeout. Running in background. Original attempts died at epoch 6/8; smaller batch should complete. Log: `cifar_seed0_relaunch.log`. |
| H3 | Ternary-quantized (−1, 0, +1) MLP weights keep accuracy on digits (the LUT network has no weights; corrected 2026-10-21) | `demo/ternary/ternary_mlp.py`, 5 seeds, vs float MLP and LUT | **FAILED** (post-training ternarization: mean drop 10.7 points, worst 18.9, 5 seeds; `demo/ternary/ternary_mlp_output.txt`). Quantization-aware training is a new hypothesis, H7, not yet tested. |
| H4 | GPU block size 8192 gives 1.74× on the CMP count kernel | `python3 bench/block_sweep.py 200` on the CMP | needs CMP |
| H5 | The GPU ALU ceiling is ~2× above measured DRAM rates | `bench/gpu_ballot_ceiling.cu` on V100 and RTX 3060 | needs GPU |
| H6 | Cascade gate with calibrated margin saves cost at ≤1 point loss | `demo/cascade/`, real expensive tier | needs API key |
| H7 | Trit-valued (k=3) LUT network: each neuron reads K trit inputs and writes one trit; table has 3^K entries. Packing 5 trits/byte between layers. Compare with binary LUT net and float MLP on digits, 5 seeds. Pre-register before running. | `demo/trit/trit_lut.py` (to build) | not run |
| H8 | Base-k generalization: LUT networks over base k (k=2,3,4,5) show a table-size vs accuracy curve with a peak at small k, given fixed samples per cell | sweep k on digits at fixed total training samples | not run |
| H10 | Annealed soft-to-hard hardening removes the H1 regression on digits and breast cancer, 5 seeds | `demo/bench_fix/PREREG_anneal.md` | **FAILED**: digits 91.7→90.2 (regresses every seed), cancer 92.9→92.2 (regresses on 3 of 5 seeds); mismatches 0 |
| H12 | Learned 3-level hidden thresholds (2610.21825, sec. VII) match or beat the soft binary LUT on digits, 5 seeds, zero mismatches | `demo/h12/PREREG.md`, `demo/h12/h12.py` | **PASSED against the soft LUT** (every seed, mean +1.81 points, mismatches 0). Caveats: the model is threshold-quantized with float linear layers, not an integer LUT, so the exactness claim does not transfer; against the float 64-unit MLP it is ahead on 4 of 5 seeds (93.52 ± 0.59 vs 93.15 ± 0.95). Errata 2026-10-21: an earlier draft of this row said it trails the MLP on all seeds; that was wrong. |
| H12-adult | Learned 3-level thresholds match or beat the soft binary LUT on Adult income, 5 seeds, zero mismatches (`demo/h12/PREREG_adult.md`) | `demo/h12/h12_adult.py` | **PASSED**: H12 81.3% mean vs soft LUT 79.0%, every seed ahead (+1.9 to +3.5 points), mismatches 0/1,835 checked rows. Majority 76.1%. Float MLP-64 81.9%, logistic 84.5%: H12 is close to the MLP and below logistic regression. Float linear layers, so not an integer LUT. |
| H12-int | Integerizing the learned-threshold model (integer weights, integer thresholds, integer arithmetic) keeps digits accuracy within 1 point, 5 seeds (`demo/h12/PREREG_integer.md`) | `demo/h12/h12_int.py` | **PASSED**: worst delta -0.19 points, mean ~0; integer vs float model disagree on 1–4 of 540 test images per seed (threshold rounding). Pure int64 forward pass. |
| H12-adult-int | Integerizing the learned-threshold model on Adult keeps accuracy within 1 point of float H12, 5 seeds (`demo/h12/PREREG_adult_integer.md`) | `demo/h12/h12_adult_int.py` | **PASSED**: worst delta −0.10 points (deltas −0.10 to +0.15); integer vs float disagree on 177–276 of 14,653 test rows per seed (~1.5%, more than digits' ~0.4%). Pure int64 forward pass. Data: `/tmp/adult.pkl` is rebuilt by `demo/data/get_adult.py` (OpenML adult v2); the rebuild's content hash matches the file these results used (verified 2026-10-21). |
| H12-tlogit | Quantizing the output logits to ternary {−1,0,+1} with argmax keeps digits accuracy within 2 points, 5 seeds (`demo/h12/PREREG_ternary_logit.md`) | `demo/h12/ternary_logit.py` | **FAILED**: ternary accuracy ~31% vs float ~93%, worst delta −64 points. Diagnosis: pure ternary scores tie (avg 3.4 classes at the top; 91% of rows have ties), so argmax falls back to the lowest index. A non-ternary tiebreak would fix it but breaks the ternary claim. Not tuned after seeing the result. |
| H11 | Genetic search over hard LUT bits and wiring matches the soft baseline on digits, 5 seeds | `demo/genetic/PREREG.md`, `ga_lut.py` | **FAILED** on all 5 seeds: test 23.9, 30.0, 31.5, 35.0, 33.3% (mean 30.7%) vs soft 91.7%. Exact on every seed (0 mismatches). Logs: `demo/genetic/results.jsonl`, `ga_rest.log`. |
| H14 | Table state (purity of the final output pattern on training data) predicts held-out correctness, AUROC ≥ 0.65 on 4 of 5 seeds and above random on all (`demo/tablestate/PREREG.md`) | `demo/tablestate/tablestate.py` | **FAILED** on 5 of 5 seeds: purity AUROC 0.52–0.53; MLP confidence AUROC 0.84–0.88 (the float baseline is a fair comparison). Cause: 95% of test inputs have zero training support under the 100-bit output key, so purity is 0 for nearly every input. The measure is too coarse to be useful at this table size. Recorded as a failure; not retuned after seeing the result. |
| H9 | Cache residency: random-lookup cost rises with table size past L2 (`demo/residency/PREREG.md`) | `bench/residency/residency.c` | **FAILED rule 2** (sequential baseline 2.27× faster than lookup at 4 KiB; rule set in advance). Rule 1 held: 1.3 ns (4 KiB) → 1.4 (512 KiB) → 10.4 (8 MiB) → 20.3 ns (128 MiB). `demo/residency/RESULT.md`. |

A hypothesis moves to §III only when its test has been run and logged.

## VI. Bibliotheca: sources of truth

- `NUMBERS.md` — the single register of every published figure, with status.
- `PAPER.md` — the paper, with its claim audit.
- `research_notes/`, `reports/` — prior-art research and its report.
- `demo/` — reproducible experiments, each with a `REPRODUCED.md` where applicable.
- `notes/` — earlier research notes. Some are superseded; `NUMBERS.md` wins on conflict.

## VII. Errata

Errors are fixed in place, dated, and the correction is cited. Known open items:
- The IRLS / Neyman-Pearson derivation cited in older drafts has no code in this repository (`engine/` is absent from the repo and its history). Either restore it or drop the claim.
- Several investor-facing drafts (`LAUNCH.md`, `BLOG_POST.md`, `README_NEW.md`) still contain retracted figures. They are marked "not for publication" and must be rewritten against `NUMBERS.md` before use.

## VIII. Avenue F — mia + CORETEX synthesis

**Status (2026-10-21):** Phase 1 PASS

Lane-expressible decision kernel integrated into mia:
- Kernel wrapper in `mia/core/lane_decision_kernel.py`
- Test suite: `tests/test_lane_expressible_kernel.py` (3 tests, all pass)
- Exactness: 0/65,536 mismatches (tier V proof)
- Phase 1 (Criterion A, C): PASS; Phase 2 (speed ≥0.95× copy) pending
- Plan: `AVENUE_F_SYNTHESIS.md`; results: `AVENUE_F_RESULT_PHASE1.md`

## IX. Agent conduct

- Prefer measurement to assertion. If a number is not in a log, say so.
- Do not claim consciousness, general AI capability, or "replacement" of neural networks. Nothing here tests those.
- When asked to "push the limits", propose a test with a pass and a fail outcome, then run it.
- When a result fails, record it as a result.

*Ex veritate, scientia. Ex scientia, potentia.* (From truth, knowledge. From knowledge, capability.)
