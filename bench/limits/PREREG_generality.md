# Pre-registration: is "every kernel is a copy" a law of the class, or luck of one rule? (2026-10-21)

Every CORETEX measurement (CPU + 5 GPUs) used ONE rule: Z=-1143+40t-32r on 16 bits. Claim under test:
the zero-compute-gap ("every kernel is a copy") is a property of bounded-state decisions in general, not that
rule. Test with THREE different rules of increasing arithmetic cost, same 16-bit input, same harness:
  R1 (baseline): the linear rule, approve iff 5t-4r >= 143.
  R2 (nonlinear): approve iff t*t + r*r <= 8192 AND (t ^ r) & 1 == 0  (two mults, a xor, two compares, an and).
  R3 (heavy): approve iff popcount(t*r) is odd AND t+r is in [40,160]  (mult, popcount, parity, range).
All three: exact against their own scalar reference on all 65,536 states (a wrong kernel must fail this).
Metric: decide-time / copy-time (byte-for-byte copy of the same input, same output width), 4 threads, best of 7.

PASS (law holds): all three rules within 1.15x of copy (compute gap stays < 15% even as ops grow).
FAIL (rule-specific): any rule's gap exceeds 1.15x - then the zero gap was about the cheap rule, not the class.
Reported either way. This is the generality test the fleet never ran.
