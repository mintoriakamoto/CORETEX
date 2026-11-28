# CORETEX Grid Interlock — Phase I SBIR Abstract

*All performance figures are reproduced from repository logs and are verifiable by running
`python -m pytest grid/`, `python -m grid.dnp3_detector`, and `coqc proofs/gate.v`.*

---

## Phase I Abstract (300 words)

**Problem.** Industrial control systems (ICS) and SCADA networks protecting electric grid infrastructure are
attacked through DNP3 and Modbus protocol manipulation — commands that disable unsolicited reporting,
trigger cold or warm restarts, enumerate devices, or replay control traffic. Existing detectors are built on
floating-point inference engines that lack formal correctness guarantees and produce no tamper-evident
record of their decisions. When an operator asks "did the detector run, and what did it decide?" in the
aftermath of a grid event, there is no cryptographically verifiable answer.

**Solution.** CORETEX Grid Interlock is a compiled integer decision forest purpose-built for inline
ICS/SCADA attack detection. Rather than invoking a floating-point model at packet time, the system compiles
a trained random forest into a byte-exact integer kernel — every decision is a lookup and compare over
fixed-width integers with no floating-point arithmetic in the hot path. The kernel operates behind a
cryptographically verified gate: at startup the gate hashes the kernel and fails closed if the digest does
not match, refusing all requests rather than serving a corrupted or tampered detector. The fail-closed property of the gate is formally verified in Coq. The Phase I deliverable extends
this formal verification to cover the full detection pipeline, including protocol framing and feature
extraction. Every decision the gate makes is recorded in a SHA-256
hash-chained, Ed25519-signed audit log, creating a cryptographic chain of custody from packet arrival
to detection outcome.

**Innovation and demonstrated performance.** On the DNP3 Intrusion Detection Dataset (Zenodo 7348493,
Radoglou-Grammatikis et al.), the current 32-tree, depth-6 detector achieves 99.11% accuracy across
nine attack classes versus an 88.89% majority-class baseline — a +10.22 percentage-point improvement.
Spec-exact compilation is verified: the integer kernel produces zero mismatches against its
floating-point specification on all 1,026,137 training rows. End-to-end latency with the signed log
enabled measures 71.75 µs at p50 on a 2-vCPU instance, well within the 17 ms PMU reporting interval
required for inline deployment at a substation.

**Phase I deliverable.** Cook Labs AI will extend the compiled integer detector to cover the Modbus
protocol alongside DNP3, delivering a combined Modbus+DNP3 attack detector as a single kernel with a
unified signed audit log. Formal Coq verification will be extended from the current fail-closed gate
property to cover the full detection pipeline, including protocol framing and feature extraction.
Success criteria: (1) Modbus detector achieves accuracy within 5 percentage points of the DNP3
result on a labeled Modbus dataset using the same 32-tree, depth-6 architecture and seed-consistent
methodology; (2) zero spec mismatches on the combined kernel; (3) Coq proof compiles cleanly for the
extended pipeline; (4) p50 latency remains below 500 µs with both protocols active.
