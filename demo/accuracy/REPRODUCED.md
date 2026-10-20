# Independent reproduction of demo/accuracy

Date: 2026-10-20. Machine: 4 vCPU Intel Xeon @ 2.10 GHz, AVX-512BW, gcc 13.3.0, numpy 2.5.3, sklearn 1.9.1.
Method: copied demo/accuracy to a scratch directory, deleted the built binary and all generated files, ran `bash run_all.sh` unchanged (exit 0, 86.8 s). The repo was not modified.

## Accuracy: reproduced exactly
- results.json regenerated from scratch is identical (parsed-JSON equality) to the committed file.
- rule_k2_bc.txt is byte-identical (B=1268, A=[-40,-12], N=114, expected positives 65,789,473).
- Pipeline split logic checked by reading accuracy.py: scaler, feature selection (fit_quant_rule), quantization min/max (rule["lo"], rule["hi"]) and integerization all use only Xtr. No train/test leakage found.

## Kernel correctness check: weaker than the write-up says
1. The committed check runs on 114 test rows and on the 1e8-row tile, which is those same 114 rows cycled. Only 108 distinct states appear, and none has Z == 0 (checked directly from rule_k2_bc.txt).
2. Mutants built from a copy of kernel_int.c in the scratch directory:
   - m1: `>` changed to `>=` in the AVX-512 compare. Shipped run: exit 0 (NOT caught).
   - m3: bias B changed to B+1 in the AVX-512 path. Shipped run: exit 0 (NOT caught).
   - m2: wrong coefficient (A2 replaced by A1). Shipped run: exit 1 (caught).
   - m4: bit order within each 32-bit word reversed. Shipped run: exit 1 (caught).
3. Exhaustive harness (scratch/mut/exh.c, all 16,384 states of the 128x128 domain, compared with the integer formula):
   - unmodified kernel_int.c: 0 mismatches (exact).
   - m1 and m3: 10 mismatches each. These are the 10 zero-Z states of this rule.
   - m2: 1,211 mismatches. m4: 502 mismatches.
   So the kernel is exact, and an exhaustive check would catch every mutant, but the shipped check does not cover the Z==0 boundary.
4. accuracy.py's "exhaustive exactness" (exactness(), lines 87-104) compares the int64 integer rule with a float64 evaluation of the same integers. Float64 is exact below 2^53, so this comparison is close to a tautology. It does not test the C kernel and does not test the float spec from NUMBERS.md section 1. The real integerization loss (0.20% of k=2 states at mx=40) is measured separately against the unrounded rule and is not zero.
5. Zero-Z states are denied, and this is consistent with approve iff Z > 0 in both numpy and C. Learned rules here do have zero states (69 over 25 folds at mx=40). The NUMBERS.md "Z is never 0" proof only applies to the 40/32/1143 coefficients.

## Throughput: exact outputs, unstable timing
Single thread is stable across four runs: decision 5.16e9 to 5.45e9 rows/s best (median 4.99e9 to 5.27e9). Copy baseline 6.6e9 to 11.1e9 rows/s best.

4 threads varies by about 3.5x between runs:
| run | decision best | decision median | copy best | decision/copy (best) |
|---|---|---|---|---|
| committed log (2026-10-20, original) | 2.76e10 | 2.29e10 | 4.50e10 | 0.61 |
| my run 1 | 9.15e9 | 6.90e9 | 1.38e10 | 0.66 |
| my run 2 | 2.12e10 | 1.94e10 | 4.83e10 | 0.44 |
| my run 3 | 2.12e10 | 1.82e10 | 2.47e10 | 0.86 |
| my run 4 | 3.22e10 | 2.46e10 | 5.05e10 | 0.64 |

Note: run 3's copy best (2.47e10) differs from the others, so the best-to-best ratio is not stable across runs either. The copy-parity claim (ratio near 1.00) is not reproduced on this container. Across runs the ratio sits between about 0.4 and 0.9, and the earlier 0.98x figure in NUMBERS.md comes from a different kernel (dec_mask512, 3-byte copy baseline), not from this run.

Other checks:
- Timed regions exclude memset and include only the kernel call. The bitmap is compared with the scalar reference after every run, so the compiler could not drop the work.
- Units: decisions and rows are the same thing here. Output is 1 bit per row (bitmap), copy writes 1 byte per row, and the decision reads 2 bytes per row. The byte-level comparison is therefore apples to oranges, as the caveats say.
- Reported headline numbers are best-of-7. Medians are 10 to 50 percent lower. Headlines should use median with the spread shown.
- MLP timing: batch 1.72e6 to 1.78e6 rows/s best (median 1.19e6 to 1.74e6), 1-row calls 3,336 to 3,365 per second best. These are indicative only, as the caveat says.

## Verdict
Accuracy numbers reproduce exactly and show no leakage. The C kernel is correct (exhaustively verified here), but the committed correctness check misses boundary mutants, and its "exhaustive exactness" is near-tautological. The throughput best-of-7 numbers are noisy, and the copy-parity ratio is not stable across runs.

Scratch artifacts (not in repo): /tmp/claude-0/-home-user-CORETEX/ccdbd933-a2c6-5e0e-809b-b681031fabb1/scratchpad/acc and .../scratchpad/mut
