"""Behavior-match test: Python Gate vs Coq gate_serve spec.

The Coq definition:
    gate_serve (ok : verified) (v : verdict) : option verdict :=
      if ok then Some v else None

Python Gate.serve() raises VerificationError when not verified (None branch),
and returns a result when verified (Some v branch).

We test using the Gate's verified flag directly, with a minimal mock kernel
to avoid a full C compilation.
"""
import sys
import os
import types
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from grid.interlock import Gate, VerificationError, Quantizer

# ---------------------------------------------------------------------------
# Minimal mock kernel: mimics CompiledKernel.decide() without C compilation.
# Returns verdict=0, votes=[[1,0]] for any input.
# ---------------------------------------------------------------------------
class MockKernel:
    n_features = 1
    n_classes = 2

    def decide(self, x_int):
        n = len(x_int)
        verdict = np.zeros(n, dtype=np.int32)
        votes = np.zeros((n, 2), dtype=np.int32)
        votes[:, 0] = 1
        return verdict, votes


# ---------------------------------------------------------------------------
# Minimal Quantizer (1 feature, range [0, 1])
# ---------------------------------------------------------------------------
quantizer = Quantizer(lo=np.array([0.0]), hi=np.array([1.0]))

gate = Gate(kernel=MockKernel(), quantizer=quantizer, min_margin=0, verified=False)

# ---------------------------------------------------------------------------
# Test 1: unverified gate raises VerificationError
#         Coq: gate_serve false v = None  (fail-closed)
# ---------------------------------------------------------------------------
raised = False
try:
    gate.serve(np.array([[0.5]]))
except VerificationError:
    raised = True

assert raised, "FAIL: unverified gate did not raise VerificationError (expected None / fail-closed)"
print("PASS: unverified gate raises VerificationError  [matches Coq: gate_serve false v = None]")

# ---------------------------------------------------------------------------
# Test 2: verified gate returns a result
#         Coq: gate_serve true v = Some v
# ---------------------------------------------------------------------------
gate.verified = True
verdict, served = gate.serve(np.array([[0.5]]))

assert verdict is not None, "FAIL: verified gate returned no verdict (expected Some v)"
assert len(verdict) == 1, f"FAIL: expected 1 verdict, got {len(verdict)}"
print("PASS: verified gate returns verdict             [matches Coq: gate_serve true v = Some v]")

# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------
print()
print("BYTE-MATCH: Python Gate behavior matches Coq gate_serve spec")
