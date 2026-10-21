# Result: instructions per decision, 512-bit int16 kernel (2026-10-21)

Source: dec_packed.s (gcc -O3 -march=native -mprefer-vector-width=512 -S). Correctness: check_packed.c, 0 / 65,536 mismatches.
Loop body processes 64 states per iteration = two zmm halves of 32 decisions.

Per 32-decision half, vector instructions in the loop (from the assembly):
- arithmetic/compare for Z and flags: 12 (vpandq x2, vpsllw x3, vpaddw x2, vpsrlw x2, vpsubw, vptestnmw, vpcmpw)
- output formatting: 2 (vmovdqu16 blend, vpmovwb narrow), plus one vinserti64x4 and one store per 64 states

Total: 12 ALU+mask ops per half (12 per 32 decisions), 14 with output formatting, about 14.5 per 32 once the shared insert and store are amortized.

PRE-REGISTERED RULE: at most 10 per 32 decisions = PASS. Measured 12 (arithmetic only) to 14.5 (with output) = **FAIL**.

Consequence: the NUMBERS.md section 5b estimate of 8-12 integer ops per decision is not wrong by much, but it is per scalar decision. Packed lanes already amortize that to about 0.4-0.5 vector ops per decision. The fused ALU ceiling therefore depends on lane width and issue rate, not on the op count alone, and the FAIL means the 10-op target would need restructuring (for example, precomputing 5t-4r in the producer, which the register already suggests).
