# Pre-registration: instructions per decision, 512-bit int16 kernel (2026-10-21)

Question: how many vector instructions does the packed-lane decision kernel need per 32 decisions?
Measured from the compiler's assembly for the inner loop, not timed. Load-independent.
Kernel: 32 states per zmm (int16 lanes), rule Z = 40t - 32r - 1143, approve iff Z > 0 and flags zero.
PASS: the inner loop has at most 10 vector ALU/mask instructions per 32 decisions (loads and stores counted separately).
FAIL: more than 10. Then the fused-ALU ceiling in NUMBERS.md section 5b is not the binding limit and the estimate there is wrong.
Correctness: the kernel must reproduce the float spec on all 65,536 states (0 mismatches) before the count counts.
