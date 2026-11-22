# Outreach: INL Cybercore Integration Center

**To:** Cybercore Integration Center, Idaho National Laboratory
**Subject:** Coq-Verified Fail-Closed Gate + Spec-Exact Integer Compilation for DNP3 IDS — Requesting Technical Review

---

We are writing to share CORETEX Grid Interlock, a compiled integer decision forest for DNP3 intrusion detection, and to invite critique from INL's grid security researchers.

**Formal verification.** The fail-closed property of the integrity gate is proved in Coq — theorem `fail_closed` in `proofs/gate.v`, compilable with `coqc`. A kernel with any byte-level modification is caught at load time and the gate refuses to serve. This is not a test; it is a mechanically checked proof.

**Spec-exact compilation.** The trained random forest is compiled to a byte-exact integer kernel. We verified zero mismatches across all 1,026,137 training rows between the floating-point specification and the integer kernel. The compiled form has no floating-point arithmetic in the hot path, making runtime behavior fully deterministic and auditable.

**Detection result.** On the Zenodo 7348493 DNP3 Intrusion Detection Dataset (Radoglou-Grammatikis et al.), 32 trees at depth 6 achieve 99.11% accuracy across 9 attack classes, against an 88.89% majority-class baseline. DISABLE_UNSOLICITED detection is 100%; STOP_APPLICATION is 98.5%.

**Honest limitations.** We maintain a public CLAIMS register. Of the 17 tracked claims, 10 are supported with reproducible evidence. We explicitly disclaim: Modbus capture analysis (not yet in repo), command-level trip blocking (not demonstrated beyond flow-level), GPU throughput figures (unit errors found and retracted), and CIFAR-10 accuracy (wrong dataset, retracted). INL engineers should find `CLAIMS.md` and `docs/TECHNICAL_BRIEF.md` more useful than any summary we could provide.

We are seeking independent reproduction and any technical objections before we consider further publication. We would value your team's assessment.
