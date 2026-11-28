# Formal Verification Scope — CORETEX Grid Interlock

*This document is the first stop for a formal methods reviewer. It states precisely what is
and is not proved, with file locations and theorem names.*

---

## What IS proven

All proofs live in `proofs/gate.v`. Compile with `coqc proofs/gate.v`.

| Theorem | Statement | Significance |
|---|---|---|
| `fail_closed` | `forall v : verdict, gate_serve false v = None` | When verification fails, the gate always returns None — no output is possible |
| `serve_requires_verification` | `forall (v r : verdict), gate_serve false v = Some r -> False` | A None-returning gate cannot produce a verdict; the None case leads to a contradiction |
| `verified_necessary` | `forall (ok : verified) (v r : verdict), gate_serve ok v = Some r -> ok = true` | Verified = true is the only path to any verdict |

The function under proof is `gate_serve` (3 lines):

```coq
Definition gate_serve (ok : verified) (v : verdict) : option verdict :=
  if ok then Some v else None.
```

Coq extraction to OCaml is confirmed: `proofs/gate.ml` is produced by
`Extraction "proofs/gate.ml" gate_serve.` at the end of `gate.v`. Behavioral equivalence
between the extracted OCaml and the Python gate is verified by `proofs/test_gate_extract.py`.

---

## What is NOT proven

The following components are **not** formally verified as of this commit:

- **The integer decision forest** — the compiled random forest kernel (`grid/compiled_kernel.py`,
  `grid/dnp3_detector.py`); correctness is established by exhaustive test against the
  floating-point specification (0 mismatches on 1,026,137 rows), not by proof.
- **The quantizer / feature extraction pipeline** — the DNP3 flow-feature computation and
  discretization steps that produce inputs to the forest.
- **The protocol framing layer** — DNP3 and Modbus packet parsing.
- **The signed audit log** — `grid/signed_log.py`; correctness is established by integration
  tests (18 grid tests including chain-integrity check), not by proof.

---

## What Phase I will prove

The Phase I SBIR deliverable extends formal verification beyond the gate function to cover the
full detection pipeline:

1. **Quantizer invariants** — bounds and monotonicity properties of the feature-extraction
   and discretization steps.
2. **Forest spec-match** — a proof that the compiled integer forest computes the same decision
   as its floating-point specification on all inputs in the bounded integer domain.

The Phase I Coq proof is expected to compile cleanly and cover these two additional components
before the final deliverable review.

---

## Reading the proof

```
proofs/
  gate.v                 Source of all current theorems (compile with coqc)
  gate.ml                OCaml extraction of gate_serve (produced by coqc gate.v)
  test_gate_extract.py   Behavioral equivalence test between OCaml and Python gate
  VERIFICATION_SCOPE.md  This document
```

A reviewer wishing to check the proofs independently:

```bash
coqc proofs/gate.v        # compiles gate.v and produces gate.ml; exits 0 on success
python proofs/test_gate_extract.py   # verifies OCaml extraction matches Python behavior
```

---

*Last updated: 2026-11-28. Maintained by Jonathan Cook, Cook Labs AI.*
