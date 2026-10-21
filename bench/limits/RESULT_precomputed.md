# Result: precomputed linear term (2026-10-21), per PREREG_precomputed.md

Test B (exactness): check_precomp.c, 0 / 65,536 mismatches vs the float spec. PASS.

Test A (instruction count): dec_precomp.s, gcc -O3 -march=native -mprefer-vector-width=512.
Inner loop per 32 decisions:
  vmovdqu16  load (32 x int16)
  vpcmpw     compare L >= 143 -> mask         <- the only vector ALU/mask instruction
  kmovd      store the 32-bit mask
plus three scalar index/loop instructions.
Vector ALU/mask instructions per 32 decisions: 1. Limit: 6. PASS.
Before (dec_packed.s, state in, byte out): 12 arithmetic, about 14.5 with output formatting.

Test C (timing): NOT RUN. The machine is loaded (CIFAR job, load average about 3.5 on 4 vCPUs).
Deferred until the load condition in the pre-registration holds.

Limit, as stated in advance: the arithmetic moved to the producer. This is a whole-pipeline gain only where
the producer already computes t and r. Bytes per decision on input are unchanged (2 B of L instead of 2 B of
state); output drops to 1 bit per decision.

## Test C result (2026-10-21 18:00 UTC, idle machine after container restart, load avg 0.66-0.71)
4 threads, n = 2^28, best of 7. Source: bench/limits/results_testC.txt.
stored-state 8.86e9/s, precomputed consumer 12.23e9/s, ratio 1.38x, disagreements 0.
Pre-registered rule: >= 1.5x. **FAIL** (1.38x). Consumer only; producer cost not included.
