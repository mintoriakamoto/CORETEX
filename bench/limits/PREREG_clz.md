# Pre-registration: valid leading-zero rule (2026-10-21)

Replaces the invalid rule E (constant predicate; see RESULT_predict.md). Predicate on the FULL 16-bit state:
  P(s) = clz16(s) >= 3  <=>  s < 8192   (independent reference: s < 8192, not the clz expression).
Predicate is non-constant: it is True on exactly 8192 of 65,536 states (verified in the test).
Prediction written before timing: copy class (<1.3x) on this AVX-512 CPU (AVX-512CD exists; uncertain whether the
compiler emits a lane leading-zero instruction for 16-bit data).
PASS: 0 mismatches vs s<8192 on all 65,536 states, the predicate count equals 8192, and the timed ratio is <1.3x.
FAIL: any of those. A FAIL on the ratio is a result; the prediction is not tuned.
Must-fail: a deliberately off-by-one predicate (s < 8193 and s <= 8191 variants) must register mismatches.
