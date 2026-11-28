## CORETEX Grid Interlock — Technical Brief

CORETEX Grid Interlock is a compiled integer decision forest purpose-built for ICS/SCADA attack
detection on DNP3 networks. Rather than running a floating-point model at packet time, the system
compiles a trained random forest into a byte-exact integer kernel; every decision is a lookup and
compare over fixed-width integers with no floating-point arithmetic in the hot path. The kernel is
loaded behind a cryptographically verified gate: at startup the gate hashes the kernel and refuses to
serve if the digest does not match. Every decision the gate makes is recorded in a SHA-256
hash-chained, Ed25519-signed log. The fail-closed property of the gate function is formally verified
in Coq (proofs/gate.v — Theorem fail_closed: for any input v, an unverified kernel produces no
output; Coq extraction to OCaml confirmed; detector pipeline formal verification is a Phase I
deliverable). End-to-end
latency on a 2-vCPU cloud instance is 71.75 µs (p50), well within the 17 ms PMU reporting interval,
making the design viable for inline deployment in a utility SOC or substation DMZ.

**Verified capabilities**

- **99.11% DNP3 attack detection** across 9 attack classes — DISABLE_UNSOLICITED, STOP_APPLICATION,
  COLD_RESTART, DNP3_ENUMERATE, DNP3_INFO, INIT_DATA, REPLAY, WARM_RESTART, plus NORMAL class — vs.
  88.89% majority-class baseline (+10.22 pp); 32 trees, depth 6, seed 0; pre-balanced train/test
  split (`grid/dnp3_results.json`)
- **Spec-exact compilation**: 0 mismatches on all 1,026,137 training rows — the integer kernel
  byte-matches its floating-point specification on every checked input (`grid/dnp3_results.json`)
- **Fail-closed gate**: a corrupted kernel is detected at load time and the gate refuses to serve any
  request (`grid/test_interlock.py`)
- **Formally verified (gate function only)**: fail-closed gate property formally verified in Coq
  (proofs/gate.v — Theorem fail_closed: for any input v, an unverified kernel produces no output;
  Coq extraction to OCaml confirmed; detector pipeline formal verification is a Phase I deliverable);
  three theorems proved: `fail_closed`, `serve_requires_verification`, `verified_necessary`
- **Cryptographic audit trail**: SHA-256 hash-chained, Ed25519-signed decision log wired into
  `Gate.serve()` via `enable_log()`; 18 grid tests pass including chain-integrity check
  (`grid/signed_log.py`)
- **End-to-end latency**: p50 71.75 µs, p95 101.82 µs, p99 162.10 µs — single row, signed log
  enabled, 8-tree/depth-6 forest, synthetic data, 1000 calls, 2-vCPU cloud
  (`grid/e2e_latency.json`)
- **PMU decision time**: 20 ns (1 tree) to 4.85 µs (64 trees) — well under the 17 ms PMU reporting
  interval; measured kernel-only on 2-vCPU cloud (`grid/results.json`)

**What is NOT claimed**

- **Modbus capture analysis**: not yet in repo; Modbus support is planned but no measured results
  exist (CLAIMS.md row 8)
- **GPU throughput figures**: under revision — unit errors found in prior published figures; the
  991.2e9 decisions/s and 522e9/s fleet figures are not supported as stated (CLAIMS.md rows 14–16)
- **CIFAR-10 accuracy**: not applicable — CORETEX Grid Interlock is a network-protocol attack
  detector, not a vision classifier; the 95.4% figure cited in earlier drafts referred to a
  different dataset and is retracted (CLAIMS.md row 12)
- **Command-level trip blocking**: the integer forest distinguishes DISABLE_UNSOLICITED and
  STOP_APPLICATION at the flow level; command-level separation has not been demonstrated
  (CLAIMS.md row 10)

**Reproduction**

Every number above is reproducible from this repository:

```
python -m pytest grid/          # interlock, chain-integrity, and all 18 grid tests
python -m grid.dnp3_detector    # 99.11% result → grid/dnp3_results.json
python -m grid.bench_e2e        # latency → grid/e2e_latency.json
coqc proofs/gate.v              # Coq proof of fail-closed property
```

**Dataset**

DNP3 Intrusion Detection Dataset, Zenodo 7348493, CC-BY 4.0.
Radoglou-Grammatikis et al. Flow-level features; 9 attack classes.
