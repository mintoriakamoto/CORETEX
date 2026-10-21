# Pre-registration: predict copy-speed class before timing (2026-10-21)

Criterion under test (candidate, n=1 ISA): a bounded decision runs near copy speed iff every operation has a
per-lane SIMD form on AVX-512 (add, shift, bit-logic, compare, multiply-by-constant, min/max).
Operations assumed NOT lane-expressible: table gather (byte lookup), per-16-bit-lane popcount, per-lane
leading-zero count (no 16-bit form in AVX-512CD), division/modulo by a non-constant.

Predictions written BEFORE timing:
  A  (t ^ r ^ (t>>1)) & 1 == 0                      : LANE   -> predicted copy class (<1.3x)
  B  (t*r) % 7 == 3  (constant modulus)             : LANE   -> predicted copy class (<1.3x)
  C  T[t] & 1 with a 128-byte table T               : NOT    -> predicted slow (>1.3x)
  D  min(t,r) >= 40 && max(t,r) <= 100              : LANE   -> predicted copy class
  E  clz16(t|r) >= 3  (16-bit leading zeros)        : NOT    -> predicted slow (>1.3x)

PASS of the criterion: all five predictions correct (ratio <1.3x exactly for LANE, >1.3x for NOT).
FAIL: any miss. A miss is a result and corrects the criterion; it is not tuned away.
Exactness: each rule checked against its own scalar reference on all 65,536 states (0 mismatches required).
