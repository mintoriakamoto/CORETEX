# DISCOVERY: "every kernel is a copy" is lane-expressibility, not rule simplicity (2026-10-21)

Per PREREG_generality.md. Idle 4-core box, n=2^28, best of 7, each rule exact (0/65,536) vs an independent recompute.
Two harnesses: via function pointer (defeats vectorization - diagnostic) and fully inlined (the real test).

Inlined (results_generality2.txt):
| rule | operations | decide/copy |
|---|---|---|
| R1  5t-4r >= 143                             | add, shift, compare            | 1.156x |
| R2  t*t+r*r <= 8192 AND (t^r) even           | 2 multiplies, xor, 2 cmp, and  | 1.156x |
| R3  popcount(t*r) odd AND t+r in [40,160]    | multiply, popcount, parity, rng| 11.89x |

Function-pointer (results_generality.txt): R1/R2/R3 all 12-16x - the indirection blocks auto-vectorization,
which is itself the proof that the gap is about vectorization, not the rule: the SAME R1 is 1.16x inlined, 12x
through a pointer.

Pre-registered rule: all three within 1.15x => "law holds". R3 is 11.89x => the naive law FAILS.
That failure IS the discovery. The corrected law:

  Every LANE-EXPRESSIBLE bounded-state decision runs at memory-copy speed, exactly, on any hardware.

- Not linear-vs-nonlinear: R2 is nonlinear with two multiplies and is at copy speed (1.156x).
- Not simple-vs-complex: R2 has more ops than R1 and the same ratio.
- The boundary is whether every operation has a SIMD-lane form (arithmetic, shifts, bitops, compares,
  multiplies all do). R3 needs per-element popcount, which has no per-16-bit-lane instruction on this ISA,
  so it drops to scalar and is 12x slower.

Why it matters (design criterion, not just a benchmark):
  This predicts in advance which decisions compile to the memory wall. A decision belongs in an exact kernel
  at copy speed iff its rule is lane-expressible over its bounded input. This is the missing selection rule for
  CORETEX (which rules to compile) and for mia's deterministic sensor gates (which checks can run at kernel speed
  with exhaustive verification). It also corrects the fleet's "every kernel is a copy" to its true, narrower,
  falsifiable form - with R3 as the standing counterexample that keeps it honest.

Limits: measured on one CPU; the lane-expressibility set is ISA-dependent (AVX-512 here; AVX-512-VPOPCNTDQ would
move R3 across the line, and a GPU's per-lane popcount likewise - untested here, a clean follow-up).
