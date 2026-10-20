# REPRODUCED: verdictword (M=32 integer experts, AVX-512 vs scalar reference)

Reviewer: skeptical reproducer, 2026-10-20. Machine: 4 vCPU Intel Xeon @ 2.10 GHz, AVX-512F, gcc 13.3.0, L3 reported as 260 MiB (`lscpu`). A `python3 -I accuracy.py` job was using ~228% CPU during part of the run, so 4-thread numbers are contaminated.

Build and runs were done in a scratchpad copy, not in this directory. `verdictword.c` sha256 matched the original (`4eb3c6b7...8041`). Build with the stated flags produced no warnings.

## Verdict: holds for correctness; the cache and copy-ratio caveats are wrong; 4-thread numbers are not usable

### Validated (a check could have failed, and the negative controls prove it)

- **Exhaustive 65,536-state AVX vs scalar agreement: 0 mismatches**, reproduced in 3 clean runs (`verdictword.c` lines 195-214, `check_one` lines 111-122).
- **Random stream 1e8 states: 0 mismatches**, reproduced 3 times.
- **Negative control: 1231 mismatches with band 17**, reproduced 3 times (lines 230-241).
- **Mutation testing (done here, in /tmp scratch copies):** the check catches the bugs it targets.
  - m1, swapped pdep deny/escalate: 65,473 code mismatches, 53,448 consensus mismatches.
  - m2, escalate not forced to zero on flagged states (line 86 removed): 37,263 mismatches.
  - m3, consensus majority `>=` instead of `>` (line 96): 309 consensus mismatches. This mutant also hits the bench path, so the check covers the shared function.
  - m4, flag test on bit 15 instead of bits 14-15 (line 84): 16,384 mismatches.
  - m6, decode pext mask corrupted (line 107): 16,384 decode mismatches.
  - m5, `>=` instead of `>` at line 82: 0 mismatches. This is an **equivalent mutant**, because the band check already escalates m=0 for BAND=16. A zero here is correct, not a gap in the check.
- **No dead-code elimination:** the count-only consensus mode still runs at a rate distinct from the copy kernel (2.26e8 vs 2.5e9 rows/s). `objdump` shows 19 pdep/vpcmpw/vpabsw instructions in the binary. The consensus accumulator is printed (`acc=17624091`, identical every run).
- **Units are consistent:** rows/s x 32 = expert-decisions/s (5.0466e8 x 32 = 1.615e10). B/row = 2 + out bytes. bytes/s = rows/s x B/row.

### Scope limits (not contradicted, but do not over-read the 0 mismatches)

- Both paths share `A`, `B`, `C`, `BAND` and the flag/escalate rules (lines 41-50, 61-64). The check proves the AVX kernel implements *this spec*. It does not test the spec against NUMBERS.md (`z = -0.9 + 4.0*(t/127) - 3.2*(r/127)`, integer `Z = -1143 + 40t - 32r`). `verdictword.c` contains no float reference.
- **The decision mix is driven by the flag rule.** Flagged states (blk != 0) are 75% of the 65,536 states and deny all 32 experts. The reported 12.06% approve / 86.85% deny / 1.09% escalate therefore describes the flag-free quarter: approve 48.2%, deny 47.4%, escalate 4.4% of flag-free expert-decisions. Do not read the headline mix as a workload property.
- Train/test leakage: not applicable. There is no learned model or split in this experiment.

### Rates (1 thread): reproduced, with a larger spread than the author states

Three clean runs of the mask kernel (`u32 mask out`, 2 B in + 4 B out): 4.96e8, 5.07e8, 5.27e8 rows/s. That is a 6.2% spread. Run_output.txt and run_output_2.txt show 1%, but three runs are needed to see the real spread. The 1-thread copy baseline spread is 3.9%.

Captured rates for the other 1-thread kernels, reproduced within the same tolerance:
- codes, 2-bit: 3.96e8-4.06e8 rows/s
- codes + consensus: 2.36e8-2.41e8 rows/s
- consensus count-only: 2.22e8-2.27e8 rows/s

### Finding: the "5x slower than copy" caveat depends on input size and is wrong for the stated regime

`run_output` caveat 2 says the copy baseline is "streaming" and that the 1-thread mask kernel is about 5x slower than copy because the measurement is DRAM-streaming. The sweep below (1 thread, same binary with `NBENCH` changed, `-DNBENCH_VAL`) shows this is an L3 effect at the reported n.

| n (rows) | total arrays | copy rows/s | mask rows/s | copy / mask |
|---|---|---|---|---|
| 2^16 | ~1 MB | 4.96e9 | 5.31e8 | 9.3x |
| 2^20 | ~30 MB | 2.65e9 | 5.17e8 | 5.1x |
| 2^23 (reported) | ~120 MB | 2.21e9 | 5.00e8 | 4.4x |
| 2^25 | ~480 MB | 8.97e8 | 5.04e8 | 1.78x |

At the reported n = 2^23, the copy baseline is served from the 260 MiB L3, not DRAM. Only at 2^25 does the copy fall to a DRAM-bound rate. The kernel rate is flat across n (5e8), which is what a compute-bound kernel should show. So:
- The "5x" figure is an L3-resident ratio, not a DRAM ratio.
- The "DRAM-streaming, not an L1 one" wording is incorrect for the reported size.
- In a DRAM-bound regime (2^25) the 1-thread gap is about 1.8x, so the kernel is still not at copy speed, but the gap is much smaller than headlined.

The 4-thread picture is worse. At 2^25, 4-thread mask / 4-thread copy = 0.47.

### Finding: the consensus "1.7x" is consensus compute, not the extra byte

The caveat attributes the 1.7x slowdown from codes-only (3.99e8) to codes+consensus (2.36e8) to the extra output byte, and says the count-only codes baseline was not measured. The run itself does report a count-only consensus row (2.26e8, no store). That row is nearly identical to codes+consensus (2.36e8). So the cost is the popcount/anydeny computation, not the store. The store-free consensus compute alone is about as slow as the full consensus-with-store. The "1 extra byte" explanation is not supported.

### 4-thread numbers: not usable

- The mask kernel at 4 threads ranges from 5.6e8 to 1.8e9 rows/s across runs (author run_output_2 1.77e9; my runs 0.56e9, 0.63e9, 0.64e9; sweep 1.26e9 at 2^23). That is a 3x spread.
- The 4-thread copy baseline ranges from 1.1e9 (my runs) to 8.3e9 (one of my runs, 14x spread between best and worst reps), and to 9.7e9 at 2^23 in the sweep. The "anomalously below 1-thread" observation in run_output is noise from shared vCPUs, not a property of the kernel.
- Reported rates are best-of-7 (`verdictword.c` lines 288-291, `rows = n/best`). Medians are 10-30% lower for the 4-thread rows. Use medians, not best.

### Other

- The 4-thread copy spike and 14x spread were observed while `accuracy.py` was using ~228% CPU. Re-run on an idle box before quoting any 4-thread figure.
- Nothing here is compared to the fleet kernel or to NUMBERS.md figures, and nothing here changes tiers in notes/TRUE_NUMBERS_AND_BYPASS.md.

## Tiers

- **Validated:** exhaustive and random-stream AVX vs scalar agreement with negative control and mutation checks (see above). Scope: this spec and this implementation only.
- **Reproducible:** 1-thread mask / codes / consensus rates (within about 6%), and the consensus-compute cost pattern.
- **Void as stated:** "5x slower than copy" as a DRAM-streaming result (wrong at the reported n); "1.7x from the extra byte" (contradicted by the run's own count-only row); any 4-thread figure from this run.
- **Hypothesis:** whether the kernel reaches copy speed on a DRAM-bound multi-core box. Not tested here.
- **Not applicable:** train/test leakage.

## Paths

- Scratchpad rebuild, mutants, sweep and run captures: `/tmp/claude-0/-home-user-CORETEX/ccdbd933-a2c6-5e0e-809b-b681031fabb1/scratchpad/repro/` (`run1.txt`..`run3.txt`, `m_*.c`, `nb.c`, `nb_*` binaries)
- Source: `/home/user/CORETEX/demo/verdictword/verdictword.c`
- Author captures: `/home/user/CORETEX/demo/verdictword/run_output.txt`, `run_output_2.txt`
