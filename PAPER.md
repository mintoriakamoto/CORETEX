# A Tableless Integer Decision Kernel: Exact Against Its Specification, Limited in Accuracy, and Gated by How It Is Called

**Author:** Jonathan Cook, Independent Researcher
**Date:** 2026-10-19 (revised 2026-10-20 after external review)
**Repository:** `/home/user/CORETEX` (all repo-relative paths below are relative to this root)

---

## 0. How to read this paper

### 0.1 Evidence tiers

| Tier | Meaning |
|---|---|
| **V** Validated | An independent check was run that could have failed, and it passed. Negative controls were included where possible. |
| **R** Reproducible | A recorded measurement or script exists, but only one environment was used, the output is not archived in this repo, or the source is a terminal capture not in this repo. |
| **H** Hypothesis | A mechanism or prediction not yet tested in a way that could fail. |
| **X** Void | Withdrawn: wrong unit, contaminated run, unsourced, or contradicted. Not used as a result. |

Two rules apply throughout:

- **Capture-only values are R at best.** The 2026-10-01 terminal captures are not in this repo (`NUMBERS.md:4`). Any value that exists only there is R, and it stays R only if no note lists it as void.
- **Voided values stay void.** `notes/TRUE_NUMBERS_AND_BYPASS.md:43-53` lists the values it voids. This paper follows that list.

The 2026-10-01 fleet captures predate `bench/guard.py`. Their idle state at measurement is unknown, and contention was found in the same period (`notes/BLIND_SPOT.md:11-21`). Fleet numbers therefore cannot rule out contention.

### 0.2 Units

| Term | Meaning |
|---|---|
| **row** | one input state (16 bits) producing one output, single model |
| **decision** | one (state, model) verdict. Equals a row for one model |
| **answer** | one state checked against M expert models (M-expert). Not a single-model rate (§6) |
| **B/dec** | bytes per decision as labelled in the source. Count-only = 2 B (input only). u8 output = 3 B (2 B input + 1 B output). 1-bit mask output = 2.125 B. **Caveat:** the CPU label "1 B/dec" (`NUMBERS.md:38`) cannot include a 2-byte input, so it is unresolved (§4.4). |
| **copy kernel** | a streaming copy used as the bandwidth baseline. The GPU copy kernel's rates are not in this repo (§4.1). |
| **device-resident** | the kernel runs on the accelerator with its input already there. Earlier drafts called this "in-process"; that label hid the GPU/host distinction (§5.2). |

### 0.3 Byte and bus caveat

The bus denominators (1,332 GB/s for the CMP 170HX) are not backed by a vendor spec or a measured copy bandwidth in this repo. `notes/AUDIT2.md:19` and `results/WHAT_I_DID.md:163` assert the value. Every bus percentage in this paper is therefore **R-unverified**.

---

## 1. Abstract

We describe a 16-bit integer decision rule, `Z = −1143 + 40t − 32r`, approved when `Z > 0` and the flag bits are zero. It uses no lookup table and no gather.

**Exactness (V).** An argument from parity (`Z ≡ 1 mod 8` and `Z` is odd, so `Z ≠ 0`) and an exhaustive check of all 65,536 states give 0 mismatches against the float specification. Mutants that change the rule are caught with named failing states, so the check can fail (§3, §8; `demo/formal/proof_log.txt`; `demo/transport/results/summary.txt`). The check covers the formula as written in `NUMBERS.md`, not the fleet binary (§8.3).

**Accuracy limit (R).** The rule is a fixed 2- to 3-feature linear threshold. On two public datasets it reached 86.6–88.8% on breast cancer (seed 0; 25-fold means 84–91%) and 71–75% on digits. Float baselines reached 95–98% and 89–98% (R; `demo/accuracy/results.json`). It does not replace a neural network, and no accuracy comparison against one on a task the kernel is meant for has been made (`NUMBERS.md:130`).

**Call path (R).** The kernel runs far faster than the calls to it. Same-machine ratios on the repo's own container are 5.6×10⁵× for one HTTP request per round trip, 635× for a 10,000-state HTTP batch, and 6.2× for a raw TCP binary round trip (R; `demo/transport/results/summary.txt`). Fleet figures from the 2026-10-01 captures give ratios of 8.16×10⁸× for one unbatched call, but those compare a GPU rate with a host-side request rate and are cross-machine and cross-unit, so they are not speed ratios (§5.2).

**Copy-speed parity (R, qualified).** The "decision kernel costs the same as a copy" result is **not established on the CPU in general**. On the repo's 4-vCPU Xeon, the 1-bit AVX-512 mask kernel ran at 0.90–0.99× the rate of a 3-byte copy in three runs on 2026-10-20 (copy÷kernel 1.01–1.11). Plain u8 output ran at 1.57× the copy cost (§4.3). The GPU copy-parity figure (1.00–1.02×, five-card statement) has no copy-kernel rate in this repo (R-unsourced; §4.1). The best captured count-only GPU rate is 522.23e9 decisions/s on a CMP 170HX (R; `NUMBERS.md:32`).

---

## 2. Origin (narrative, not a result)

The project began as an attempt to gate automated security testing. The author ran several machines and agents for penetration-test style work and wanted a fast, auditable admission check (a "scope gate") in front of each action. Benchmarking the transport between the agents led to the observation that the cost of asking a decision dominated the cost of making it. Mining-kernel work on the same hardware, performed for throughput measurement, produced the register-residency and cache-residency results in §4 and §9.

Two parts of that origin are not results in this paper. The scope gate was never built: a search of this repository finds no implementation, and the claim is treated as a design idea (`notes/AUDIT3.md:82-93`; §10). The multi-machine setup is documented only by the hostnames in `NUMBERS.md:38` and `notes/TRANSFERABLE.md:95-101`; no inventory is verified here.

---

## 3. The kernel and the exactness proof

### 3.1 Specification

From `NUMBERS.md:15-18`:

```
t = bits 0-6,  r = bits 7-13,  blk = bits 14-15 (flags)
float spec:  z = −0.9 + 4.0·(t/127) − 3.2·(r/127),   approve iff z > 0 and blk == 0
integer:     Z = 1270·z = −1143 + 40t − 32r           (1270·4/127 = 40, 1270·3.2/127 = 32)
```

The state space is 128 × 128 × 4 = 65,536 states (V; `NUMBERS.md:12`, `demo/formal/formal_check.py`).

### 3.2 Parity argument

`40t − 32r` is a multiple of 8, and `−1143 ≡ 1 (mod 8)`, so `Z ≡ 1 (mod 8)`. Z is therefore odd and never zero. Since `−1 ≡ 7 (mod 8)`, Z also never equals −1. The smallest |Z| is 1, which corresponds to |z| = 1/1270 ≈ 7.9 × 10⁻⁴. That margin is far above double-precision rounding, so the integer sign equals the float sign on every state (V; `NUMBERS.md:20`).

**Scope.** The never-zero result is a property of the shipped coefficients (40, 32, 1143). It is not a general property of integer rules. Learned rules with `mx = 40` do have zero-Z states: 69 over 25 folds (`demo/accuracy/REPRODUCED.md:24`). §7.4 discusses the consequence.

The count of Z = −7 states follows by arithmetic. `Z = −7` means `5t − 4r = 142`. With `0 ≤ t, r ≤ 127`, this has 25 solutions (r = 2, 7, …, 122, with t = (142 + 4r)/5). Over four flag values that is 100 states, of which 25 have `blk = 0`. This is the source of the 25 mismatches in the −1135 mutant (§3.4).

### 3.3 Exhaustive check

| check | result | tier | source |
|---|---|---|---|
| integer vs float reference, 65,536 states, repro harness | 0 mismatches; 6,175 approvals | V | `bench/dec_int_repro.c`; `demo/formal/proof_log.txt` |
| exhaustive over states, transport harness (C, Python, HTTP, TCP paths) | 0 mismatches on every path | V | `demo/transport/results/summary.txt` |
| exhaustive over states, mask kernel (AVX-512, 1-bit out) | 0 / 65,536; 0 stream mismatches (2026-10-20 runs, §4.3) | V | `bench/dec_mask512.c` output |
| fleet GPUs, count-only and u8 kernels | "0 / 65,536 on every card" | R | `NUMBERS.md:22` (capture, not in repo) |

**Limit on the last row.** `NUMBERS.md:24` states that the repro's flag rule (`blk ≠ 0 → deny`) is a stand-in, and that the fleet kernel's flag handling is not in this repository. The GPU exhaustive claim is therefore a claim about the capture, not about code in this repo.

### 3.4 Negative controls

The check can fail. Mutants and their results:

| mutant | exhaustive mismatches | tier | source |
|---|---|---|---|
| flag ignored (`blk` not tested) | 18,525 | V | `demo/transport/results/summary.txt` CONTROL line |
| constant −1135 (threshold one step off; Z = −7 states flip) | 25 | V | `summary.txt` CONTROL; `demo/transport/results/mutant.jsonl` (both rows set for n = 1,048,576 and 67,108,864, const −1135) |
| constant −1141 (equivalent, see below) | 0 | V | `summary.txt` CONTROL line |
| AVX-512 band widened to 17 | 1,231 states | V | `demo/verdictword/run_output.txt` |
| `>` changed to `>=` (equivalent on the shipped coefficients) | 0 | V | `demo/formal/proof_log.txt` M3 |

**Why −1141 is equivalent.** `−1141 ≡ 3 (mod 8)`, so the argument is not a residue argument. Z is odd and `Z ≡ 1 (mod 8)`, so the values near zero are `…, −7, 1, 9, …`. Shifting the threshold by 2 gives `Z + 2 > 0`, which holds iff `Z ≥ −1`, and since `Z ≠ −1` this is iff `Z ≥ 1`, that is, iff `Z > 0`. No sign changes on the domain.

**Why `>` versus `≥` is equivalent.** Z is never 0 (§3.2), so the two comparisons agree on every shipped state. This does not hold for learned coefficients (§7.4).

### 3.5 Robustness margin

Allowing each float coefficient (−0.9, 4.0, −3.2) to move by at most ε changes the sign of z on some state only when ε ≥ 1/3770 ≈ 2.65 × 10⁻⁴, attained at (t = 127, r = 123) (V, exact rational arithmetic; `demo/formal/proof_log.txt:43`). This is analytic, not a hardware result.

---

## 4. The copy law and the bytes-per-decision model

### 4.1 GPU: decisions cost what copies cost (R, unverified in repo)

| card | u8 out (3 B/dec) | count-only (2 B/dec) | count-only ÷ u8 | source |
|---|---|---|---|---|
| CMP 170HX | 413.80e9 | **522.23e9** | 1.26× | `NUMBERS.md:32` |
| Tesla V100 | 246.50e9 | 381.38e9 | 1.55× | `NUMBERS.md:33` |
| RTX 3060 | 109.81e9 | 163.99e9 | 1.49× | `NUMBERS.md:34` |
| GTX 1660 Ti | 82.54e9 | 130.41e9 | 1.58× | `NUMBERS.md:35` |
| RTX 2080 Ti | 6.85e9 | — | — | `NUMBERS.md:36`: faulty card, stuck at 645 MHz; excluded |

All rates are R (2026-10-01 captures, not in repo). The copy-parity statement "decision ÷ copy kernel = 1.00×–1.02× on four healthy cards" cites `NUMBERS.md:75`. **No GPU copy-kernel rate appears in `NUMBERS.md`** (its §2 table has no copy column). The statement is therefore **R-unsourced** and is not an in-repo result. `NUMBERS.md:75` says "five cards"; the 2080 Ti is excluded as faulty (`NUMBERS.md:36`), so four cards is the correct count.

**Bus utilization (R-unverified denominator).** Using the byte labels as given:

- 522.23e9 × 2 B = 1,044 GB/s, **78%** of the 1,332 GB/s bus (computed).
- 413.80e9 × 3 B = 1,241 GB/s, 93% (computed).
- `NUMBERS.md:76` states 1,227 GB/s at 2 B/dec (92%). That value equals 408.604e9 × 3 B = 1,226 GB/s, which is the 3-byte label applied to a rate that appears only in the capture (§4.4). **Whether `NUMBERS.md:76` is a mislabel is a hypothesis (H).** Testing it needs a copy-bandwidth run at 2 B and at 3 B per decision on an idle CMP 170HX with `bench/guard.py`.

### 4.2 Output removal

Removing the u8 output byte raised the count-only rate by 1.26×–1.58× across the four healthy cards (computed from §4.1; `NUMBERS.md:77` states "+26% to +58%"). The wider "1.24×–1.99×" range in older notes (`notes/AUDIT.md:53`, `notes/BIG_PICTURE.md:22`) is not reproduced by any table row and is withdrawn (§9, row 2).

### 4.3 CPU: copy parity depends on the output form and the size

Measurements on the repo's 4-vCPU Xeon @ 2.1 GHz, AVX-512 (`NUMBERS.md:42-66`). The column is **copy rate ÷ kernel rate**, so 1.00 is parity and a larger number is slower.

| form | kernel rate | copy rate used | copy ÷ kernel | tier | source |
|---|---|---|---|---|---|
| copy, 1 thread | (baseline) 4.42e9 | — | 1.00 | R | `NUMBERS.md:46` |
| decide u8 out, 1 thread | 2.81e9 | 4.42e9 | 1.57 | R | `NUMBERS.md:46` |
| decide u8 out, 4 threads | 10.46e9 | 16.39e9 | 1.57 | R | `NUMBERS.md:48` |
| int16 lanes, 512-bit, 4 threads | 12.37e9 (37 GB/s) | 17.1e9 | 1.38 (`NUMBERS.md:49` prints 1.39) | R | `NUMBERS.md:49` |
| AVX-512 compare-mask, 1-bit out, repo run | 16.6e9 | 16.9e9 | 1.02 | R | `NUMBERS.md:59` |
| same kernel, run 1 of 2026-10-20 (2.125 B/dec vs 3 B) | 13.60e9 | 15.14e9 | 1.11 | R | scratchpad log, below |
| same kernel, run 2 of 2026-10-20 | 17.14e9 | 17.32e9 | 1.01 | R | scratchpad log, below |
| same kernel, run 3 of 2026-10-20 | 16.76e9 | 16.97e9 | 1.01 | R | scratchpad log, below |

The three 2026-10-20 runs are `bench/dec_mask512.c` compiled with `gcc -O3 -march=native -fopenmp` and run unmodified, in this session. Logs: `/tmp/claude-0/-home-user-CORETEX/ccdbd933-a2c6-5e0e-809b-b681031fabb1/scratchpad/mask/run_mask512_2026-10-20.txt`, `..._rep2.txt`, `..._rep3.txt`. Each run also printed `exhaustive 0/65536 | stream mismatches 0`. These logs are not in the repo, so they are R. The earlier "1.01× audit re-run" (an unarchived run) is withdrawn in favor of these logs.

**Interpretation.**

- Plain u8 output is slower than copy on this part by 1.57×. Throughput scales with thread count (`NUMBERS.md:53`), which is the same scaling a copy shows (4.42e9 at 1 thread, 16.39e9 at 4), so linear scaling does not by itself show compute-bound behavior. The ratio is the evidence.
- The mask form ran at 0.90–0.99× the copy rate across the three runs, and at 0.98× in the repo run. The spread is about 10%, which is larger than the gap between 0.98 and 1.01. The honest summary is "close to copy speed at the default size on this box, with run-to-run variation up to 11%".
- **Byte counts differ.** The mask kernel moves 2.125 B per decision and the copy moves 3 B. Equal rate with 0.71× the bytes means the rate does not track bytes on this CPU. It does not show that bus cost is equal.
- **Size dependence.** A different kernel, the verdict-word mask (§6.1, one thread), showed copy÷mask of 9.3, 5.1, 4.4 and 1.78 at n = 2¹⁶, 2²⁰, 2²³ and 2²⁵ (`demo/verdictword/REPRODUCED.md:43-48`; a reviewer's rerun in a scratch copy, not archived in repo). The committed `demo/verdictword/run_output.txt` is at n = 8,388,608 (2²³) and gives 2.4999e9 ÷ 4.9979e8 = 5.0. The 5× figure therefore belongs to 2²³, not 2²⁵ as an earlier draft said.
- The 4-thread dec_mask512 rate was not swept against size in this pass. The 4-thread behavior of the verdict-word kernel is unstable (§6.1), so no 4-thread copy-parity claim is made beyond the table above.

**Result, stated with its conditions:** on this container, the mask form is at copy speed (0.90–0.99× of the copy rate, copy÷kernel 1.01–1.11) at the default size, in three runs. Parity does not hold for plain u8 output (1.57×). Parity at other sizes is measured only for the verdict-word kernel, where the gap at 2²⁵ is 1.78×.

### 4.4 The packing result is not consistent (R, capture-only)

Captured fleet rates with output reduced from 2 B to 1 B per decision (R; 2026-10-01 capture; `NUMBERS.md:129` gives the ratios and lists the cause as unknown; the absolute rates appear only in the capture):

| card | "2 B/dec" rate | "1 B/dec" rate | ratio (1 B ÷ 2 B) |
|---|---|---|---|
| CMP 170HX | 408.604e9 | 347.531e9 | 0.85× (slower) |
| V100 | 253.982e9 | 285.545e9 | 1.12× |
| RTX 3060 | 109.665e9 | 147.999e9 | 1.35× |
| RTX 2080 Ti | 6.845e9 | 10.651e9 | 1.56× (faulty card; excluded) |

**These "2 B" rates do not match the 2 B count-only rates in §4.1.** The CMP's 2 B rate is 408.604e9 in this table and 522.23e9 in §4.1 (`NUMBERS.md:32`). The table's 2 B values are within 0–3% of the 3 B u8 rates (413.80e9, 246.50e9, 109.81e9) and far from the count-only rates (522.23e9, 381.38e9, 163.99e9). Either the byte labels are wrong or these rows are u8 output. The byte label is unresolved, so none of the ratios here can be assigned to a byte count.

Two further corrections:

- The capture calls the change "4-bit packing", but 2 B → 1 B is a 16-to-8-bit change in the state representation, not a 4-bit one.
- The CPU rate "1 B/dec" (`NUMBERS.md:38`) conflicts with a 2-byte input. It is capture-only and its byte label is unresolved.

The CMP result (0.85×) is contrary to a "fewer bytes is faster" model. The cause is unresolved (`NUMBERS.md:129`). An ALU-unpacking cost is a **hypothesis** (H13) that has not been isolated.

### 4.5 Table-based kernels: residency, not arithmetic

Earlier table-based work (kernels that are not the champion) showed that speed depends on which memory level holds the working set (`notes/L2_CLIFF.md:24-37`, `notes/TRANSFER_MATRIX.md:8-19`). Measured on an RTX 4050 laptop (single device, R; `results/measurements.json`):

| table size | LUT speedup (arithmetic time ÷ LUT time) | source |
|---|---|---|
| 256 entries (2 KiB) | 3.79× | `notes/TRANSFER_MATRIX.md:8-19` |
| 8,192 entries (64 KiB) | 3.18× | same |
| 32,768 entries (256 KiB) | 1.05× | same |
| 65,536 entries (512 KiB) | 0.95× | same |

**Input working-set cliff, like-for-like thread count.** At 4 threads, the working set of 9 MiB gives 3.228× (`T4_N262144`) and 36 MiB gives 0.997× (`T4_N1048576`). Both are in `results/measurements.json`. The cliff sits between them and is bracketed, not resolved. The 1-thread 18 MiB result (3.774×, `T1_N2097152`) is not compared with the 36 MiB result because the thread counts differ. The mechanism is not isolated: store width (one int64 store 3.77× vs two int32 stores 1.53×) also changes the result (`notes/L2_CLIFF.md:50-53`; `results/measurements.json` `decision_lut`).

These results describe table kernels and do **not** apply to the champion kernel, which has no table (`NUMBERS.md:119`).

### 4.6 Register residency and arithmetic cost (keccak, not the decision kernel)

Replacing a runtime-indexed state array with named scalars removed a 200-byte stack frame. The keccak chain (`notes/PER_ALGO.md:8-17`) has four variants, all on the same card:

| variant | stack | registers | MH/s | source |
|---|---|---|---|---|
| rolled, runtime index `PI[]`/`RHO[]` | 200 B | 78 | 53.75 | `notes/PER_ALGO.md:12` |
| unrolled, runtime index | 200 B | 74 | 76.80 | `notes/PER_ALGO.md:13` |
| unrolled, 25 named scalars | 0 B | 111 | 761.40 | `notes/PER_ALGO.md:14` |

The decomposition of the 14.2× headline is:

- Unrolling alone: 76.80 ÷ 53.75 = **1.43×**.
- Array-to-scalars on the same unrolled code: 761.40 ÷ 76.80 = **9.9×**.
- Total: 761.40 ÷ 53.75 = **14.2×**.

The correction in `notes/PER_ALGO.md:36-52` attributes the stack-frame cost to the runtime index that forces the state into local memory, not to the declaration of the array.

**Reconciliation not done.** A separate harness (`notes/STACK_FRAME_IS_THE_SIGNAL.md`) reports 72 registers for the scalar form (line 12) and 70 registers at depth 1 (line 57), against 111 in `PER_ALGO.md:14`. Those counts come from different harnesses and are not reconciled. The 1.86× "fixed-register array" penalty at depth 1 (`notes/STACK_FRAME_IS_THE_SIGNAL.md:77`: 1,928.66 vs 3,583.06 MH/s) is from that harness and is H.

The keccak rates (761.40 MH/s and the 14.2× figure) are not in `NUMBERS.md`. The digest check that validates the keccak output is V (`notes/TRUE_NUMBERS_AND_BYPASS.md:18`); the rate itself is R from `notes/PER_ALGO.md:14`.

This is a **code-generation effect**, not a data-placement law, and it is not a DRAM-to-L1 crossing (§9).

### 4.7 Validated and reproducible results beyond the kernel

These are the strongest results in the repo that do not depend on the decision kernel. They are listed with the caveats the notes state.

- **fp64/fp32 = 1/64 (V, with a caveat).** The measured ratio equals the GA107 consumer-die ratio, which is a hardware fact not used in the benchmark (`notes/TRUE_NUMBERS_AND_BYPASS.md:22`; `notes/COMPLETE_LADDER.md:61-65`). The run was on a contended card (`results/what_i_did.csv:82`). The match is a check that could have failed; the absolute rate is not used.
- **keccak predicted-vs-measured (R, denominator-dependent).** Predicted 14.98× from `193.3 / 12.9` and 14.32× from `193.3 / 13.5`. Measured 14.20× (`notes/PREDICTIVE_LAW.md:16-19`). The predicted value depends on which latency is used, and `notes/PREDICTIVE_LAW.md:3` calls the cliff-ratio approach a heuristic, not a validated law. The result is therefore R, not V.
- **keccak digest (V).** Digest matches `hashlib.sha3_256` on two vectors (`notes/TRUE_NUMBERS_AND_BYPASS.md:18`).

---

## 5. The interface ladder

### 5.1 Same-machine ratios (R; `demo/transport/results/summary.txt`)

All rows are on the repo's 4-vCPU container, 2026-10-19. The numerator is the in-process C kernel, 2.626e9 decisions/s (u8 output, 64M-state array, one thread).

| path | rate (decisions/s) | in-process ÷ path | tier |
|---|---|---|---|
| in-process C, u8, 64M-state array | 2.626e9 | 1 | R |
| in-process C, 1M-state array (cache) | 5.501e9 | 0.48 (faster) | R |
| numpy vectorized | 9.115e7 | 28.8 | R |
| pure-Python per call | 5.182e6 | 507 | R |
| HTTP+JSON, keep-alive, one state per request | 4,669 (214 µs/request) | **5.6 × 10⁵** | R |
| HTTP+JSON batch 1,000 | 1.874e6 | 1,401 | R |
| HTTP+JSON batch 10,000 | 4.135e6 | **635** | R |
| HTTP+JSON batch 100,000 | 4.769e6 | 551 | R |
| raw TCP binary, C server, 1M states | 4.204e8 | **6.2** | R |
| raw TCP binary, Python server, 1M states | 1.560e8 | 16.8 | R |

These are the only same-machine ratios. The "6.2×" is the C binary path at 1M states; its best-of-N spread was 1.26 (`summary.txt`).

### 5.2 Fleet call paths (cross-machine, cross-unit; R; `NUMBERS.md:83-89`, capture not in repo)

The fleet table compares a device-resident GPU count-only rate with host-side request rates from another machine. The ratios it yields are **cross-machine and cross-unit**. They are not speed ratios and are not presented as such.

| path (fleet, 2026-10-01) | rate | 522.23e9 ÷ rate | label |
|---|---|---|---|
| device-resident kernel (CMP, count-only) | 522.23e9 /s | 1 | R |
| binary path, 2 B/row | 504e6 /s | 1,036 | cross-machine, cross-unit |
| JSON batch | 0.98e6 /s | 5.3 × 10⁵ | cross-machine, cross-unit |
| POST /v1/decide, one state per call | 640 /s | 8.16 × 10⁸ | cross-machine, cross-unit |
| reflex model call (LLM) | 64 /s | 8.16 × 10⁹ | cross-unit; routing a decision through an LLM, not a neural network doing the task (`NUMBERS.md:92`) |

**The "297× to 15,500,000×" range in `NUMBERS.md:92` is withdrawn.** None of its endpoints can be reproduced from the listed rates (§9, row 10). The table's own ratios run from 1.0 × 10³ (binary path) to 8.16 × 10⁹ (LLM call).

**Unreconciled gap.** The fleet's one-state HTTP rate (640/s, 1,560 µs) is about 7.3× slower than the local same-protocol rate (4,669/s, 214 µs). Only the local figure is reproduced here. The repo's keep-alive loopback round trip was 7,948 ns on another run (`notes/TRANSPORT_DECOMPOSED.md:18-26`). These three numbers are not reconciled, and the gap is listed as hypothesis H15 (§10). Headline call-path ratios should carry this 7× spread.

### 5.3 Transport decomposition (R; one workload, one machine)

From `notes/TRANSPORT_DECOMPOSED.md:18-26` (32-threshold LUT, 4-byte request, 8-byte response, median of 3):

| step | ns per round trip | increment |
|---|---|---|
| S0 direct function call | 9.3 | 1× |
| S1 shared-memory ring | 116 | 12.5× |
| S2 AF_UNIX socket | 3,237 | 27.9× |
| S3 TCP loopback binary | 6,960 | 2.15× |
| S4 HTTP/1.1 + JSON keep-alive | 7,948 | 1.14× |

The increments multiply to 855 (12.5 × 27.9 × 2.15 × 1.14 = 854.8), and the note reports a measured S0→S4 ratio of 856 (`notes/TRANSPORT_DECOMPOSED.md:26`). Computed directly, 7,948 ÷ 9.3 = 854.6. The two differ by the rounding of the 9.3 ns baseline, so the total is 855 ± 1. The 27.9× step is one syscall boundary; it is not the whole transport cost (`notes/TRANSPORT_DECOMPOSED.md:57-58`). The attribution of the S1 cost to cross-core cache-line transfer is a **hypothesis** with no counter evidence (`notes/TRANSPORT_DECOMPOSED.md:63-67`).

### 5.4 Device boundary: a measured rung that batching does not cover (R, RTX 4050 only)

The repo measures the boundary between device and host directly (`notes/BOUNDARY_LADDER.md:17-26`, `bench/zerocopy_cliff.cu`). For a 4-byte round trip on the RTX 4050:

| design | round trip | × DRAM access (193 ns) |
|---|---|---|
| C: persistent kernel polling a mapped flag | **1.70 µs** | 8.8 |
| B: zero-copy, kernel touches mapped host memory, with launch | 5.10 µs | 26.4 |
| A: `cudaMemcpy` H2D, launch, `cudaMemcpy` D2H | 9.50 µs | 49.2 |

These are single 4-byte round trips. They do not measure batch throughput, and they do not change the §5.1 and §5.2 ratios. They show that how the host is in the loop changes the device-boundary cost by 5.5× on the same card (`notes/BOUNDARY_LADDER.md:26`).

**Correctness hazard.** Two cache-control bugs made the persistent kernel hang or return stale answers (`notes/BOUNDARY_LADDER.md:73-85`): a host-side load hoisted out of a spin loop (100/100 timeouts), and device-side L2 caching of mapped host memory (100/100 timeouts before the fix). The fix is `ld.global.cv` / `st.global.wt` on the device and a `volatile` read on the host. The note states that a kernel that polls a cached line "returns stale answers silently", which is worse than a hang. Any use of this design must test for that failure.

### 5.5 Summary of the gap

The kernel runs far faster than any single-request call path, and batching narrows the same-machine gap: 5.6 × 10⁵× at one request per round trip, 635× at 10,000 states per batch (§5.1). Batching is the first lever on the call path, and its effect is measured here (R). A device-resident persistent kernel is the second lever, and its round trip is measured for one card (§5.4). Whether these levers close the rest of the gap at fleet scale is untested (H5, H15).

---

## 6. The unit trap: rows, decisions, and M experts

### 6.1 Verdict-word experiment (V for correctness; R for rates)

`demo/verdictword/verdictword.c` runs M = 32 experts per row. Each expert returns approve, deny, or escalate, and the results pack into a 32-bit mask (or 64-bit 2-bit codes). The check compares the AVX-512 path with a scalar reference over all 65,536 states and over 10⁸ random states, with 0 mismatches in every category (V; `demo/verdictword/run_output.txt`). The negative control (band 17) gives 1,231 mismatches (V).

**Scope.** Both paths share the coefficients and flag rules, and `verdictword.c` contains no float reference. The check shows that the AVX kernel implements this spec, not that the spec matches `NUMBERS.md`. Flagged states are 75% of the states and deny all 32 experts, so the printed decision mix describes the flag-free quarter (`demo/verdictword/REPRODUCED.md:27`).

Rates from `demo/verdictword/run_output.txt` (n = 8,388,608 rows, best of 7):

| output form | 1 thread rows/s | 1 thread expert-decisions/s (× 32) | 4 threads rows/s | tier |
|---|---|---|---|---|
| u32 approve mask (2 B in, 4 B out) | 4.9979e8 | 1.5993e10 | 1.2091e9 | R |
| u64 2-bit codes (2 B in, 8 B out) | 3.9930e8 | 1.2778e10 | 6.3135e8 | R |
| codes + consensus (2 B in, 9 B out) | 2.3595e8 | 7.5504e9 | 4.9561e8 | R |
| consensus count only (2 B in, 0 B out) | 2.2563e8 | 7.2200e9 | 4.4461e8 | R |
| copy baseline u64 (2 B in, 8 B out) | 2.4999e9 | — | 1.1243e9 | R |

**Caveats.**

- The 4-thread copy (1.12e9) is slower than the 1-thread copy (2.50e9). The copy baseline does not scale, so it is not a usable baseline at 4 threads. The 4-thread figures are contaminated by a `python3 -I accuracy.py` job using ~228% CPU during part of the run (`demo/verdictword/REPRODUCED.md:3`). Medians of the 4-thread rows are 10–30% lower than the best-of-7 values (`REPRODUCED.md:65`). The 4-thread rows are shown for completeness and are not a result.
- The 1-thread mask kernel spread across the three reproduction runs in `demo/verdictword/REPRODUCED.md:32` was 4.96e8 to 5.27e8 rows/s (6.2%). Those runs were made in a scratch copy by a reviewer and are not archived as logs in the repo. The committed log's value (4.9979e8) is in the table above.
- The "1.7×" slowdown from codes to codes + consensus is consensus computation, not the extra output byte. A count-only consensus run with no store reached 2.26e8, nearly the same as codes + consensus (2.36e8) (`REPRODUCED.md:57-59`).

### 6.2 Applied to the public figures

- **991.2e9 "decisions/s" (V100)** is M = 32 answers. At 32 experts per row this is about **31.0e9 rows/s** (`NUMBERS.md:69`). It is not a single-model figure and is not comparable with 522.23e9 (`NUMBERS.md:32`).
- **"1.252 trillion rows/s" (fleet + CPU)** is the sum of separately measured single-model rates on different machines. The four healthy GPUs sum to 522.23 + 381.38 + 163.99 + 130.41 = 1,198.01e9 rows/s. Adding the Ryzen 9950X's 53.27e9 gives 1,251.28e9, which the capture reports as 1.252e12 (`NUMBERS.md:32-38`). The sum is **void as a rows/s figure**. The machines did not run concurrently, the byte labels differ (2 B for GPUs, 1 B for the CPU, §4.4), and the capture's "32-core CPU" label does not match the Ryzen 9950X in `NUMBERS.md:67` (16 cores).
- **"108.2 quadrillion per day"** is 1.252e12 × 86,400 = 1.082e17. This is the whole sum, not a term of it. Its parts are: fleet, 1.198e12 × 86,400 = 1.035e17 (103.5 quadrillion/day); CPU, 53.27e9 × 86,400 = 4.60e15 (4.6 quadrillion/day). Both parts and the total are void because they sum non-concurrent runs. The earlier draft's "211.8 quadrillion/day" added the fleet term to a total that already contained it, and is deleted.

---

## 7. Accuracy against baselines, on real data and on synthetic data

### 7.1 Real-data experiment (R; `demo/accuracy/results.json`, `demo/accuracy/REPRODUCED.md`)

Tasks: breast cancer (30 features, binary) and digits (64 features, label digit ≥ 5). Protocol: 5-fold stratified CV, seeds 0–4 (25 folds), features selected and quantization bounds fit on the training fold only (`results.json` config; `REPRODUCED.md:9` confirms no leakage). The CORETEX-style rule is a 2- or 3-feature linear threshold on 7-bit codes.

| model | breast cancer, seed 0 mean % | digits ≥5, seed 0 % |
|---|---|---|
| float logistic regression (breast: 30 features; digits: 64) | **97.89 ± 1.59** | **89.54 ± 1.37** |
| Fisher LDA | 95.43 ± 1.44 | 89.09 ± 1.89 |
| MLP (64, 32) | **97.89 ± 1.33** | **98.22 ± 1.09** |
| gradient boosting (100) | 96.49 ± 2.05 | 96.16 ± 1.03 |
| CORETEX integer rule, k = 2, mx = 40 | 86.64 ± 4.17 (25 folds: 85.17 ± 4.71) | 71.17 ± 4.49 |
| CORETEX integer rule, k = 3, mx = 40 | 88.75 ± 3.94 (25 folds: 90.72 ± 3.52) | 74.85 ± 3.31 |

Sources: `demo/accuracy/results.json` `breast_cancer.summary` and `digits_ge5.summary` (seed0 and all25 entries). Std values are the file's.

**Unfavorable result, reported as measured.** The integer rule is 9–11 points below logistic regression on breast cancer and 15–18 points below on digits. The rule is a 2–3 feature linear model, so it is not expected to match a 30-feature or 64-feature MLP. This experiment does not show that the kernel is accurate enough for any task.

**Favorable results, with scope.**

- Integer vs. float on the same codes: 0 mismatches over all states of every fold. The state counts are 16,384 for k = 2 and 2,097,152 for k = 3 (`results.json:150-170`; `accuracy.py:18`). **Tier R, not V:** the `accuracy.py` check compares int64 and float64 evaluations of the same integers, which is close to a tautology (§7.4).
- Integerization loss (the disagreement between the integer rule and the unrounded real-valued rule) is **unreconciled**. `REPRODUCED.md:23` reports 0.20% at k = 2, mx = 40. The field `int_vs_unrounded_real_disagree_mean_states` in `results.json` gives 0.000215 for that setting (k = 2, mx = 40, around line 130), and 0.026 for k = 3, mx = 4 (line 156). The units of that field are not stated, so no percentage is given here.
- Test-set agreement between the integer and float rule on the same codes: 99.54% mean for k = 2, mx = 40 (`results.json:91-95`, mean 0.99543). R.

### 7.2 Throughput alongside accuracy (R; not like-for-like)

Single-thread C AVX-512 integer kernel: 5.194e9 decisions/s best of runs (`demo/accuracy/kernel_int_output.txt:3`), and 5.16–5.45e9 across four reproductions (`REPRODUCED.md:27`). sklearn MLP batch predict: 1.72–1.78e6 rows/s best (`REPRODUCED.md:44`). These differ in unit, batch, and output, so the ratio is indicative only.

**Four-thread results are unstable, and that instability is a finding.** The same kernel at 4 threads gave best rates of 9.15e9, 2.12e10, 2.12e10, 3.22e10 and a committed-log value of 2.76e10 across runs on a shared 4-vCPU box, with copy-best rates from 1.38e10 to 5.05e10 (`REPRODUCED.md:31-36`). Medians are 10–50% lower (`REPRODUCED.md:43`). The 4-thread ratios in §4.3 carry this spread and are not stable at the level of their stated three-decimal values. Copy-parity at 4 threads is therefore not established here.

### 7.3 Synthetic accuracy wall (R; `bench/sample_wall.py`, `bench/accuracy_wall.py`, `notes/ACCURACY_WALL.md`)

A fixed 262,144-cell LUT on synthetic, nonlinear data, against logistic regression. Samples per cell = training rows ÷ 262,144. The logistic regression accuracy changes slightly per row, so it is shown per row. Values are as recorded in `notes/ACCURACY_WALL.md:9-16`:

| train rows | samples per cell | LR accuracy | LUT accuracy | LUT − LR as recorded | source |
|---|---|---|---|---|---|
| 10,000 | 0.04 | 0.688 | 0.539 | −0.149 | `notes/ACCURACY_WALL.md:11` |
| 30,000 | 0.11 | 0.683 | 0.556 | −0.127 | `:12` |
| 100,000 | 0.38 | 0.684 | 0.603 | −0.081 | `:13` |
| 300,000 | 1.14 | 0.683 | 0.694 | +0.010 | `:14` |
| 1,000,000 | 3.81 | 0.684 | 0.788 | +0.104 | `:15` |
| 3,000,000 | 11.44 | 0.684 | 0.818 | +0.133 | `:16` |

The recorded deltas differ from LR − LUT by 0.001 at 300,000 rows (0.694 − 0.683 = 0.011) and at 3,000,000 rows (0.818 − 0.684 = 0.134). This is rounding in the note; the LR column is rounded to three decimals. The scripts were not re-run in this pass.

Other sizes (`bench/accuracy_wall.py`, 120k train, one seed, as reported in `notes/ACCURACY_WALL.md` and the script): 5 features at 3 bits (32,768 cells) LUT 0.757 vs LR 0.666 (+9.1 points); 3 features at 6 bits (262,144 cells) LUT 0.616 vs LR 0.674 (−5.8 points). The table size that works depends on the data volume, not only on the kernel speed (H, one synthetic generator, one seed).

**Crossover.** The measured crossover is about one sample per cell (`notes/ACCURACY_WALL.md:18-24`). The "10 samples per cell (safe)" figure in `notes/ACCURACY_WALL.md:42` is a judgment that was not measured. The `min_support = 20` in the calibration code (`notes/THE_REAL_GAP.md:52-57`) is a different threshold. H9 is the test that decides between them.

**Important.** The built table in the repo is 256 cells (2 KiB), not 262,144 (`notes/AUDIT3.md:41-78`). The synthetic wall therefore does not bind the shipped artifact; it bounds a design that was never built.

### 7.4 Instability of the fitting procedure, and the exactness caveat (R)

A logit model fitted by IRLS on quasi-separable data reached max |w| = 191.11 with accuracy 0.9998 (`notes/VALIDATION.md:5-18`). High accuracy with divergent coefficients is a reason to check coefficient size, not a reason to trust the model. `notes/THE_REAL_GAP.md:8-40` records that the shipped model defaults are unfitted (`fitted = False`).

**Caveat on exactness.** The `accuracy.py` exactness check compares int64 arithmetic with float64 evaluation of the same integer coefficients. Float64 is exact below 2⁵³, so the check is close to a tautology (`REPRODUCED.md:23`). It does not test the C kernel and does not test the float spec in `NUMBERS.md` §1.

**Zero-Z boundary.** The shipped C-kernel test covers only 114 test rows, which cycle to 108 distinct states, and none has Z = 0 (`REPRODUCED.md:12`). Mutants that change `>` to `≥` pass that test with exit 0. The exhaustive 16,384-state harness catches the same mutant with 10 mismatches (`REPRODUCED.md:18-22`). The kernel itself is exact on the shipped coefficients; the committed test has a blind spot at the decision boundary.

**Learned rules have zero-Z states.** The never-zero result (§3.2) holds only for 40, 32, 1143. Learned rules with `mx = 40` have 69 zero-Z states over 25 folds (`REPRODUCED.md:24`). For those rules, `>` and `≥` are not equivalent, and the approve rule (`>`) must be checked at Z = 0 directly.

### 7.5 What the accuracy evidence supports

- The integer rule is exact against its own specification on the shipped coefficients (V).
- Two- to three-feature linear integer rules are materially less accurate than float linear and nonlinear baselines on the two tasks tested (R).
- Table-based decisions are sensitive to samples per cell (R, synthetic).
- Nothing here establishes accuracy relative to a neural network on a task that the kernel is meant for. `NUMBERS.md:130` says this comparison has not been made.

---

## 8. Verification by exhaustion: what it proves and what it does not

### 8.1 Formal experiment (V; `demo/formal/formal_check.py`, `demo/formal/proof_log.txt`)

| property | result |
|---|---|
| states checked exhaustively (exact rational arithmetic for spec comparisons) | 65,536 |
| integer vs exact spec, three forms | 0 failures |
| monotonicity in t and in r | 0 failures |
| flagged states that would approve without the flag test | 18,525 (none approve with the flag) |
| table T[r] and `5t − 4r ≥ 143` | 0 mismatches |
| approvals among flag-free states (blk = 0) | 6,175 of 16,384 |
| minimum absolute Z | 1 |
| robustness ε* | 1/3770 ≈ 2.65 × 10⁻⁴ |
| mutants | **5 total: 4 non-equivalent caught, 1 equivalent (M3, `Z > 0 → Z >= 0`) correctly passed** (`proof_log.txt` lines 54, 89, 124, 143, 173) |

The checker runs in about 2.6 s (`demo/formal/proof_log.txt`, §11).

### 8.2 What it proves

- For the 16-bit domain and the formula in `NUMBERS.md` §1, the integer sign equals the float sign on every state.
- The check can fail: four non-equivalent mutants (M1, M2, M4, M5) are each caught with named failing states. The fifth mutant (M3) is equivalent by §3.2 and is correctly not caught.
- The robustness margin in §3.5 is exact for the stated perturbation model.

### 8.3 What it does not prove

- **That the fleet binary matches the formula.** The fleet flag handling is not in the repo (`NUMBERS.md:24`). The GPU exhaustive claim (`NUMBERS.md:22`) rests on the capture.
- **That the float specification is the right decision rule.** Both the float and integer forms encode the same coefficients. A wrong specification is not detected.
- **Anything about faults, Byzantine behavior, or attestation.** A matching output on a fixed state table says nothing about a faulty or lying node. A repo-wide search finds no Byzantine, attestation, TPM, or enclave work (V-negative).
- **Throughput, energy, or accuracy.**
- **Machine-checked correctness.** The check is an exhaustive Python enumeration over a finite domain. No theorem prover was used.

---

## 9. What we retract

The full table of claims, with statuses, is in Appendix D. The five retractions that matter most are:

| # | claim | corrected statement |
|---|---|---|
| 1 | "CMP at 2 B/dec runs at 1,227 GB/s, 92% of bus" (`NUMBERS.md:76`) | Withdrawn as a 2 B figure. Whether it is a 3 B mislabel is H (§4.1). |
| 2 | "1.252 trillion rows/s" and "108.2 quadrillion/day" | Void: non-concurrent single-model rates on different machines. The daily total is 1.08e17, of which the fleet term is 1.03e17 and the CPU term 4.6e15 (§6.2). |
| 3 | "297× to 15,500,000× faster than every interface" (`NUMBERS.md:92`) | Not reproducible from the listed rates. The table's ratios are 1.0 × 10³ to 8.2 × 10⁹, cross-machine (§5.2). |
| 4 | "Decision kernel = copy kernel 1.00× on all five cards" and "CPU copy parity" | GPU statement is R-unsourced in this repo (no copy rates). CPU mask parity is 0.90–0.99× (copy÷kernel 1.01–1.11), size- and form-dependent (§4.3). |
| 5 | "Keccak 2.97× over lolMiner" | X. Per nonce, the lolMiner-equivalent keccak rate is 256.58 × 3 = 769.7 MH/s, and our 761.40 MH/s is 0.99× of it. The triple-hash premise is not sourced in this repo (§4.6, H7). |

---

## 10. Hypotheses and future work

Each item names the experiment that would test it and what result would count against it.

| # | hypothesis | test | would be refuted by |
|---|---|---|---|
| H1 | **GPU ALU ceiling.** Fused decisions are ALU-limited at about 2× headroom over measured DRAM rates (`NUMBERS.md:103-111`). | Count SASS instructions per decision (`cuobjdump -sass`); measure with `ncu` instruction counters on an idle card under `bench/guard.py`. Estimate the ALU ceiling from counted instructions, not assumed ones. | Measured instruction throughput at or below the measured DRAM rate, or fewer than 2× headroom. |
| H2 | **Packed compare on the GPU.** Two 16-bit decisions per 32-bit register roughly doubles ALU throughput (`NUMBERS.md:111`). | Implement `__vcmpges2`-style packed compares; check exhaustively; time against the current kernel on V100 and 3060. | No speedup, or any mismatch on the exhaustive check. |
| H3 | **SMEM is a poor LUT host (contended run; unconfirmed).** The 5× SMEM result (`notes/SMEM_VS_L1.md:7-11`) was measured on a contended card. | Clean rerun on an idle card: persistent grid of one block per SM, one-time vectorized load, occupancy-matched L1 arm, count-only output, and a 1-thread arm. Resolve the 26.0 ns anomaly (`notes/COMPLETE_LADDER.md:43-52`). | SMEM within 1.5× of L1 for random gathers on an idle card. |
| H4 | **Scope gate in kernel-bypass networking.** A kernel-level (eBPF/XDP) first-packet gate can decide with latency close to the in-process kernel. | Build the gate. Measure drop and pass latency for 10⁶ packets against a userspace service, on a test NIC, with exhaustive correctness on the admitted domain. | Latency dominated by the kernel boundary, as in §5.3 (S2/S1 = 27.9×). |
| H5 | **Batching closes the call-path gap.** Batched binary calls approach device-resident rates. | Sweep batch size (1, 10², 10³, 10⁴, 10⁵) on the binary path; plot decisions/s against the in-process rate on the same host. | Plateau well below the in-process rate at large batch. |
| H6 | **Mining symbiosis.** A table-based verdict is useful in pool-side multi-chain screening (M ≥ 16 thresholds per row) (`notes/KERNEL_SPEC.md:84-89`). | Measure an M sweep (1, 2, 4, 8, 16, 32, 64) of LUT vs arithmetic at L2-resident and DRAM-resident sizes. Build the pool-side path and measure end-to-end shares per second. | No crossover at M ≈ 16, or the LUT losing at M = 32 with an L2-resident set. |
| H7 | **Keccak core applies to Sha3x (per nonce).** Premise: a Sha3x nonce costs three SHA3-256 evaluations. This premise is **not sourced in this repo**; `notes/PER_ALGO.md:15` gives only lolMiner's 256.58 MH/s. | Implement the full Sha3x nonce path (nonce, header, target check, all evaluations) and measure accepted shares against a reference miner on the same card under `guard.py`. | Per-nonce rate at or below lolMiner on the same card. The current single-permutation evidence predicts 0.99×. |
| H8 | **Energy per decision.** The kernel is far more energy-efficient than LLM routing. | Power-meter or NVML energy counters during fixed-size runs (e.g. 10⁹ decisions), with idle baseline subtracted and the same batch size for each compared system. Report joules per decision with the measurement interval. | Energy per decision within 2× of an equivalent call through the call path, or no measurable difference. |
| H9 | **Table sizing rule.** The crossover is about one sample per cell; the 10 and 20 samples-per-cell thresholds are unmeasured. | Several seeds and two real labelled datasets (fraud, medical) with LR and a small MLP baseline; vary cells and samples per cell; report the crossover. | Crossover not at ~1 sample per cell on real data. |
| H10 | **Linear-task control.** LUT gains depend on nonlinear ground truth (`bench/sample_wall.py:8-9`). | Repeat §7.3 with a linear boundary and with quadratic-feature LR. | LUT beats quadratic LR on the linear task. |
| H11 | **Accuracy vs neural networks on a task the kernel is meant for.** | Choose a task where the kernel is the intended decision (for example a fixed admission rule), label it, and compare the kernel, LR, and an MLP on held-out data with confidence intervals. | Any gap of more than the confidence interval in favor of the MLP, which would limit the claim to "exact rule execution", not "accuracy". |
| H12 | **CPU compare-mask parity holds across sizes and machines.** | Sweep n from 2¹⁶ to 2²⁵ for `bench/dec_mask512.c` on this container, and run it on the Ryzen 9950X (`NUMBERS.md:67`). **Partly refuted for the verdict-word kernel:** its copy÷mask at 2²⁵ is 1.78× (`demo/verdictword/REPRODUCED.md:48`), above the 1.2× criterion. For `dec_mask512` the sweep has not been run, so H12 is open for that kernel. | Copy÷kernel above 1.2× at any size, on the same kernel and box. |
| H13 | **Packing (2 B → 1 B) on CMP is slower because of ALU unpacking.** | Counted instructions per decision for each form; ncu counters for both. The byte labels in §4.4 must be resolved first. | Equal instruction counts with the 0.85× slowdown remaining. |
| H14 | **Neuroscience analogy.** The kernel resembles a fixed threshold population code. | No verified material in this repo supports or tests this. It is excluded from results. If pursued, the test is a published neural decoding task with measured spike data, compared against the same linear readout. | Any direct test would replace the analogy with data. |
| H15 | **Fleet HTTP path is about 7× slower than the local same-protocol path.** Fleet 640/s and 1,560 µs (`NUMBERS.md:85`); local 4,669/s and 214 µs (`summary.txt`). | Run the local server build on the fleet host, with the same request shape; or run the fleet server build on this container. | Rates match within the local best-to-worst spread (1.11 on this path, `summary.txt`). Refuted if they match. |
| H16 | **The 8.8× device-boundary round trip is the floor for host-in-the-loop decisions on this card.** | Repeat `bench/zerocopy_cliff.cu` on another card and host, with the same cache-control fixes. | A different card or host gives a round trip below 1.7 µs with the same design. |

**Priority order:** H12 and H13 (cheap, on the existing box and fleet), H15 (explains the 7× gap that headlines depend on), H5 (call-path), H9 and H11 (accuracy on real data), H3 and H1 (GPU microarchitecture), H4 and H6 (deployment shapes), H8 (energy), H7 (hash application), H14 (exploratory).

---

## 11. Reproduction instructions

Run from the repository root `/home/user/CORETEX` unless noted. Exit status 0 means the script completed; the check results appear in the printed output.

**Exhaustive kernel check (formal):**
```
cd /home/user/CORETEX/demo/formal
python3 formal_check.py > proof_log.txt; echo exit=$?
```
Expected: 65,536 states, 0 failures for P1–P6, P7 ε* = 1/3770, five mutants (M1, M2, M4, M5 caught; M3 equivalent and passed; about 2.6 s).

**C repro, exhaustive and throughput:**
```
gcc -O2 -fopenmp /home/user/CORETEX/bench/dec_int_repro.c -o dec_int_repro
./dec_int_repro
```
Expected: 0 / 65,536 mismatches, 6,175 approvals.

**CPU compare-mask kernel (requires AVX-512BW):**
```
gcc -O3 -march=native -fopenmp /home/user/CORETEX/bench/dec_mask512.c -o dec_mask512
./dec_mask512
```
Expected: `exhaustive 0/65536 | stream mismatches 0`. The copy÷kernel ratio varies from run to run. On 2026-10-20 it was 1.01–1.11 across three runs, so repeat at least five times and report the median with the spread (§4.3). The size sweep (§4.3, H12) is not automated in this repo.

**CPU byte-output and cache tests:**
```
gcc -O3 -march=native -fopenmp /home/user/CORETEX/bench/dec_cpu_suite.c -o dec_cpu_suite && ./dec_cpu_suite
gcc -O3 -march=native -mprefer-vector-width=512 /home/user/CORETEX/bench/dec_cpu_int16.c -o dec_cpu_int16 && ./dec_cpu_int16
gcc -O3 -march=native -fopenmp /home/user/CORETEX/bench/dec_limits.c -o dec_limits && ./dec_limits
```

**Verdict-word experiment (M = 32):**
```
cd /home/user/CORETEX/demo/verdictword
gcc -O3 -march=native -fopenmp -Wall -Wextra -o verdictword verdictword.c && ./verdictword | tee run_output.txt
```
The 4-thread rows are contaminated when other jobs run. Use 1-thread rows only unless the box is idle.

**Transport ladder (all paths, correctness and throughput):**
```
bash /home/user/CORETEX/demo/transport/run_all.sh
python3 /home/user/CORETEX/demo/transport/summarize.py \
  /home/user/CORETEX/demo/transport/results/results.jsonl \
  /home/user/CORETEX/demo/transport/results/mutant.jsonl
```

**Accuracy experiment (real data, baselines, integer rule):**
```
cd /home/user/CORETEX/demo/accuracy
bash run_all.sh
```
Requires scikit-learn and numpy. `REPRODUCED.md` in the same directory records the expected values and an independent re-run that matched `results.json` exactly (`REPRODUCED.md:6-9`).

**Synthetic accuracy wall:**
```
python3 /home/user/CORETEX/bench/sample_wall.py
python3 /home/user/CORETEX/bench/accuracy_wall.py
```

**GPU runs (CUDA host only):** before any GPU benchmark, check that the card is idle:
```
python3 /home/user/CORETEX/bench/guard.py assert-idle
python3 /home/user/CORETEX/bench/guard.py watch <command>
```
Compile with `nvcc -O3 -arch=sm_89` for the RTX 4050 class. The 2026-10-01 fleet GPU numbers (§4.1) are **not** reproducible from this repository: their scripts and captures are not in it, and they predate the idle guard.

**Hardware notes.** Record the CPU model, thread count, and the output of `lscpu` with every result. The 4-vCPU container was shared with other agents during the runs above; repeat each measurement at least five times and report the median with the spread.

---

## Appendix A. Source map

| claim area | primary sources |
|---|---|
| kernel definition, proof, exhaustive check | `NUMBERS.md:10-24`, `demo/formal/`, `bench/dec_int_repro.c` |
| GPU rates and copy parity | `NUMBERS.md:28-79` (captures, R); no copy-kernel rate in repo |
| CPU rates and mask form | `NUMBERS.md:42-66`, `bench/dec_mask512.c`, `bench/dec_cpu_suite.c`, `demo/verdictword/` |
| call path (same machine) | `demo/transport/results/summary.txt`, `notes/TRANSPORT_DECOMPOSED.md` |
| call path (fleet, cross-machine) | `NUMBERS.md:81-92` (capture, not in repo) |
| device boundary | `notes/BOUNDARY_LADDER.md`, `bench/zerocopy_cliff.cu`, `bench/pcie_cliff.cu` |
| units and M experts | `NUMBERS.md:69`, `demo/verdictword/` |
| accuracy | `demo/accuracy/`, `bench/sample_wall.py`, `bench/accuracy_wall.py`, `notes/ACCURACY_WALL.md` |
| residency and table results | `notes/L2_CLIFF.md`, `notes/TRANSFER_MATRIX.md`, `notes/PER_ALGO.md`, `notes/STACK_FRAME_IS_THE_SIGNAL.md` |
| validated results beyond the kernel | `notes/TRUE_NUMBERS_AND_BYPASS.md`, `notes/COMPLETE_LADDER.md`, `notes/PREDICTIVE_LAW.md` |
| retractions | `NUMBERS.md:113-124`, `notes/AUDIT.md`, `notes/AUDIT2.md`, `notes/AUDIT3.md`, `notes/TRUE_NUMBERS_AND_BYPASS.md` |
| contamination and guard | `notes/BLIND_SPOT.md`, `notes/CLEAN_RERUN.md`, `bench/guard.py` |

## Appendix B. Items not used

The following appeared in the source material and are excluded from every result above: the 2.43 TH/s figure, 1.252 trillion rows/s, 108.2 quadrillion/day, the 211.8 quadrillion/day sum, the 490e9 rows/s numerator (except as a note-only value in Appendix C), the 297×–15,500,000× range, 682 GB/s and 184 GB/s "walls", the 21.29e9 CPU figure, the 991.2e9 figure as a single-model rate, and all items in Appendix D with status X.

## Appendix C. Non-NUMBERS values and their sources

Each value below is used in the body but does not appear in `NUMBERS.md`. A value with a note file is R (note only). A value with no file is H.

| value | used in | source file | tier |
|---|---|---|---|
| keccak 761.40 MH/s | §4.6, H7 | `notes/PER_ALGO.md:14` (rate); digest check `notes/TRUE_NUMBERS_AND_BYPASS.md:18` | R (rate); V (digest) |
| lolMiner Sha3x 256.58 MH/s | §4.6, H7 | `notes/PER_ALGO.md:15` (vendor) | R |
| keccak 53.75, 76.80 MH/s | §4.6 | `notes/PER_ALGO.md:12-13` | R |
| keccak 1,928.66 and 3,583.06 MH/s | §4.6 | `notes/STACK_FRAME_IS_THE_SIGNAL.md:77` | R (one harness) |
| 52.4e9 rows/s L2 gather | §9 | `notes/LUT_BREAKEVEN.md:71`, `notes/BIG_PICTURE.md:82` | R (notes) |
| 490e9 rows/s resident | §9 | `notes/BIG_PICTURE.md:83` | X (not in NUMBERS; numerator for 644×, void) |
| 1.74× atomic grid tuning | §9 row 27 | `notes/AUDIT2.md:67`, `notes/BIG_PICTURE.md:21` | H (notes only; no bench source) |
| phi-2 decode 85.73 tok/s; launch 1.404 µs | §9 row 49 | `notes/CLEAN_RERUN.md:7,9` | R (notes) |
| device round trip 1.70, 5.10, 9.50 µs | §5.4 | `notes/BOUNDARY_LADDER.md:22-24` | R |
| 5.194e9 dec/s single-thread AVX-512 | §7.2 | `demo/accuracy/kernel_int_output.txt:3` | R |
| 2.762e10 dec/s 4-thread (committed log) | §7.2 | `demo/accuracy/kernel_int_output.txt:4` | R (unstable) |
| verdict-word copy÷mask sweep, 2¹⁶–2²⁵ | §4.3 | `demo/verdictword/REPRODUCED.md:43-48` (reviewer rerun, not archived in repo) | R |
| 1,332 GB/s CMP bus | §4.1, §0.3 | `notes/AUDIT2.md:19`, `results/WHAT_I_DID.md:163` (no vendor spec in repo) | R-unverified |
| 9.37e9 dec/s, 28.1 GB/s (this container) | §4.3 note | `NUMBERS.md:40` (thread count and byte form not recorded) | R-unreconciled |
| 4,669 dec/s HTTP per request | §5.1 | `demo/transport/results/summary.txt` | R |
| 7,948 ns S4 round trip | §5.3 | `notes/TRANSPORT_DECOMPOSED.md:24` | R |
| accuracy and LR per row | §7.3 | `notes/ACCURACY_WALL.md:9-16` | R |
| 2,097,152 states per fold (k = 3) | §7.1 | `demo/accuracy/results.json:150-170` | V (count) |

## Appendix D. Full retraction table

Status: **X** = withdrawn. **H** or **R-unsourced** = open, with the condition stated. Rows 19, 25, 27 and 29 are open, not withdrawn.

| # | claim (where it appeared) | status | corrected statement |
|---|---|---|---|
| 1 | "Decision kernel = copy kernel 1.00× on all five cards" | X | GPU: R-unsourced (no copy-kernel rate in repo). CPU: 1.57× for u8 output; mask 0.90–0.99× (§4.3). |
| 2 | "Output removal 1.24× to 1.99×" (`notes/AUDIT.md:53`, `notes/BIG_PICTURE.md:22`, `notes/FULL_REVISION.md:71`) | X | 1.26×–1.58× (§4.2; `NUMBERS.md:77`). |
| 3 | "CMP at 2 B/dec runs at 1,227 GB/s, 92% of bus" (`NUMBERS.md:76`) | H | Equals 408.604e9 × 3 B; whether it is a 3 B mislabel is open. At 2 B, 522.23e9 gives 1,044 GB/s (78%) (§4.1). |
| 4 | "682e9/s = 98.5% of the 184 GB/s wall"; "184 GB/s is the CMP wall" | X | 184 GB/s is not the CMP bus. The CMP bus is 1,332 GB/s (unverified denominator, §0.3). The 682e9 figure was a decisions/s count at M = 64, not bytes. |
| 5 | "991.2e9 in-process decisions/s" (V100) | X | Multi-model answers at M = 32; about 31.0e9 rows/s (§6.2). |
| 6 | "1.252 trillion rows/s" and "108.2 quadrillion/day" | X | Non-concurrent single-model sums on different machines. The daily total is 1.082e17; fleet term 1.035e17; CPU term 4.6e15 (§6.2). |
| 7 | "Fleet ~6 trillion/s" | X | Projection, not measurement. Sum of the four GPUs' count-only rates is 1.198e12/s (`NUMBERS.md:32-35`). |
| 8 | "2.43 TH/s hash rate" | X | First-byte threshold classifications, not hashes (`notes/AUDIT.md:45`). |
| 9 | "21.29e9 decisions/s on i7-4910MQ" | X | No source file in the repo; listed VOID in `notes/TRUE_NUMBERS_AND_BYPASS.md:53`. Remove from `NUMBERS.md:38`. |
| 10 | "297× to 15,500,000× faster than every interface" (`NUMBERS.md:92`) | X | Not reproducible from the listed rates. Use §5.2. |
| 11 | "99.94% transport tax" | X | Compares an unbatched request to a GPU kernel (`notes/AUDIT.md:38`). |
| 12 | "~500,000× HTTP vs in-process" (`notes/AUDIT.md:38`) | X | Its numerator (490e9 rows/s) is not in `NUMBERS.md` and is not measured in the repo. Use §5.1 (635× for a 10k batch; 5.6 × 10⁵× for one request). |
| 13 | "38M× faster than neural networks (12.9 ns vs 500 ms)" | X | 500 ms was assumed; 12.9 ns is a latency, not a decision time (`NUMBERS.md:117`). |
| 14 | "12.9 ns per decision; LUT in L1" | X | The champion kernel has no table. Amortized cost is about 2 ps (1/522e9) (`NUMBERS.md:119`). |
| 15 | "Shipped model is a 64 KB LUT, 262,144 cells, 2-bit" | X | The 262,144-cell / 64 KB LUT is a theoretical target design, not a built artifact. The built table in the repo is 256 cells, 2 KiB (`notes/AUDIT3.md:41-78`). |
| 16 | "Kolmogorov-compressed model, 200,000× vs a 14 GB network" | X | No source. Accuracy vs networks is unmeasured (`NUMBERS.md:130`). |
| 17 | "Sufficient statistic" and "bounded swarm entropy" | X | Asserted, not proved; not in code (`notes/AUDIT3.md:17-37`). |
| 18 | "Three-state Approve/Deny/Escalate verdict" | X | The measured champion kernel is binary (`NUMBERS.md:12-18`). A three-state form exists only as a benchmark (`demo/verdictword`). |
| 19 | "Verdict word is a sufficient statistic for outcomes" | H | Unproved (§8.3). |
| 20 | "32 lanes from Neyman-Pearson / IRLS / Fisher LD" | X | The cited code is not in this repo (`notes/AUDIT3.md:8-32`). |
| 21 | "256 experts in one clock" / "1.4 trillion expert opinions/s via AVX-512" | X | A 512-bit register holds 32 16-bit states (`bench/dec_mask512.c`). The 5.7e9 figure was a clock-rate derivation (`notes/AUDIT2.md:84`). |
| 22 | "eBPF/XDP scope gate routes 1 ns" | X | Zero files (`notes/AUDIT3.md:82-93`). |
| 23 | "Antminer S9 ARM runs the LUT at 5–10e9/s" | X | Never tested (`notes/AUDIT3.md:97-110`). |
| 24 | "Stratum parse 5–15 ms", "HTTP+JSON 159 ns" | X | No measurement. |
| 25 | "Smem LUT is 5–10× faster" (transcript) | H | SMEM measured 5× slower than L1 in one contended run (`notes/SMEM_VS_L1.md:7-11`). Open, not settled (H3). |
| 26 | "19 TB/s shared memory" | X | Measured 2,085 GB/s conflict-free and 1,253 GB/s random on the RTX 4050 (`notes/FULL_REVISION.md:14-16`). |
| 27 | "Atomic grid tuning 1.74×" | R-unsourced | Notes only (`notes/AUDIT2.md:67`); no bench source in the repo. Cause (atomic contention) is H. Not a result. |
| 28 | "Keccak 14.2× from array-to-scalar, 25 named scalars" | R | Decomposed in §4.6: 1.43× unrolling × 9.9× scalars. Digest V; rate R (`notes/PER_ALGO.md:8-17`). |
| 29 | "Keccak 2.97× over lolMiner" | X | Per nonce the triple-hash premise is unsourced, and 761.40 ÷ (256.58 × 3) = 0.99×, not 2.97× (§4.6, H7). |
| 30 | "Decision 69–644× cheaper than hashing" (earlier "70,000×") | H | 69× depends on the 52.4e9 L2 gather rate (notes only; `notes/LUT_BREAKEVEN.md:71`). The 644× endpoint depends on 490e9, which is not in `NUMBERS.md`, and is withdrawn. |
| 31 | "Two-cliff law explains 3.82×, 3.77×, 1.52×, 0.995×, 0.16×, 1.00×" | X | 1.52× is store width; 0.16× is an unexplained M = 1 result (`notes/L2_CLIFF.md:44-69`). |
| 32 | "Every win is data placement" | X | Atomics, store width, and instruction count each explain some wins (§4.5–4.6). |
| 33 | "LUT size 64 KB fits L1" | X | x86 L1 is 32–48 KiB; 64 KiB is an L1 limit only for GPU SMEM/L1 (`notes/AUDIT.md:49`). |
| 34 | "Composed 6.04× from four wins; product 105×" | X | Input width was not composed; the ~105× product is hard-coded arithmetic (`bench/do_wins_compose.cu:80`). |
| 35 | "Strata decode +2.4% from headroom" | X | Two notes give opposing causes (`notes/CLEAN_RERUN.md:72-74` vs `notes/STRATA_AUDIT.md:71`). |
| 36 | "Serial algorithms get 14–90× from placement" | X | No algorithm measured above 16.04×; 90× is a bare pointer chase (`notes/RATIO_TRAP.md:109`). |
| 37 | "Zero-knowledge proofs over bit-exact decisions" | X | No circuit, library, or verifier exists. |
| 38 | "Formally verified (Coq/TLA+)" | X | Coq proof is planned; not yet machine-checked. Exhaustive Python enumeration over all 65,536 states is the only current verification (§8). |
| 39 | "Byzantine fault tolerance / attestation" | X | No implementation, no measurement (§8.3). |
| 40 | "Wave 1 / Wave 2 token schema; eliminates hallucination" | X | No such material in the repo. |
| 41 | "Physically unclonable / unstealable LUT in SRAM" | X | No PUF or extraction analysis exists; the champion has no table. |
| 42 | "Landauer-limited / reversible routing" | X | The map is many-to-one: about 15 bits discarded per decision (derived). No energy was measured. |
| 43 | "1000× / 31.5M× more energy efficient"; "40% lower energy" | X | Power was never measured (`NUMBERS.md:120`). |
| 44 | "Verified on Apple Silicon / NEON" | X | Not run (`NUMBERS.md:121`). |
| 45 | "Xeon E5-2699 v4 = 18 cores" | X | 22 cores (`NUMBERS.md:123`). |
| 46 | "Patent Pending" | X | No application filed (`NUMBERS.md:124`). |
| 47 | "Tensor cores and FLOPS are irrelevant for inference generally" | X | Not measured. |
| 48 | "Decode is compute-bound" | X | Phi-2 decode measured at 80% of DRAM peak, memory-bound (R; `notes/CLEAN_RERUN.md:19-30`). |
| 49 | "Measured 12.87 tok/s decode; 2.7 µs launch" | X | Contaminated by a miner on the GPU (`notes/BLIND_SPOT.md:11-32`). Clean values: 85.73 tok/s and 1.404 µs (R; `notes/CLEAN_RERUN.md:7,9`). |
| 50 | "RTX 2080 Ti at 6.85e9 is a fleet data point" | X | Faulty card stuck at 645 MHz (`NUMBERS.md:36`). |

## Appendix E. Edits required to NUMBERS.md

This revision edits only `PAPER.md`. The following edits to `NUMBERS.md` are needed so that the source of truth matches this paper. They are not applied here.

| line | current text | required change |
|---|---|---|
| 38 | "21.29e9" in the CPU list | Remove (void, `notes/TRUE_NUMBERS_AND_BYPASS.md:53`). |
| 38 | CPU "packed 1 B/dec" | Flag the byte label as unresolved; it cannot include a 2-byte input (§4.4). |
| 40 | "9.37e9 /s, 28.1 GB/s" | Record the thread count and byte form, and reconcile with the 10.46e9 at 4 threads (line 48). |
| 49 | "1.39×" | Change to 1.38× (17.1 ÷ 12.37). |
| 59 | "0.98×" | Record the baseline (16.9e9) and add the 2026-10-20 runs (copy÷kernel 1.01–1.11). |
| 75 | "1.00×–1.02× on all five cards" | Add the GPU copy-kernel rates, or mark R-unsourced. Change "five" to "four healthy". |
| 76 | "≈1,227 GB/s of a 1,332 GB/s bus (92%)" | Withdraw as a 2 B figure, or mark H (§4.1). Mark the 1,332 GB/s denominator unverified. |
| 87 | "786×" | Change to 514× (504e6 ÷ 0.98e6). |
| 89 | "reflex model call (LLM) 64 /s" | Add the capture reference (no measurement file). |
| 92 | "297× to 15,500,000×" and "8.16e9×" | Remove the range (§5.2). Keep the table ratios, cross-machine. |
| 129 | ratios 0.85/1.12/1.35 | Add the absolute 2 B and 1 B rates with their capture reference, and resolve the byte labels (§4.4). |
