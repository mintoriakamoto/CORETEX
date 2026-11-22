# Outreach: CISA ICS-CERT

**To:** ics-cert@hq.dhs.gov
**Subject:** DNP3 Attack Detection at 99.11% with Cryptographic Audit Trail — Open-Source Tool for Review

---

We have developed CORETEX Grid Interlock, a compiled integer decision forest purpose-built for inline DNP3 attack detection on ICS/SCADA networks.

**Key result:** 99.11% detection across 9 DNP3 attack classes (DISABLE_UNSOLICITED, STOP_APPLICATION, COLD_RESTART, REPLAY, and five others) on the Zenodo 7348493 dataset — 10.22 percentage points above the majority-class baseline. Every result is fully reproducible from the open repository.

**Audit trail:** Every gate decision is recorded in a SHA-256 hash-chained, Ed25519-signed log. The chain is verifiable after the fact, which supports NERC CIP-007 and CIP-010 logging requirements and can survive a regulatory review or enforcement action.

**Integrity:** The fail-closed gate is formally verified in Coq. If the kernel is tampered with at rest, the gate detects the mismatch at load time and refuses to serve — no silent degradation.

We have documented what we have not yet demonstrated (Modbus capture analysis, command-level separation) in a public CLAIMS register. The technical details are in `docs/TECHNICAL_BRIEF.md` in the repository.

We would welcome a technical review or any feedback on whether this approach fits ICS-CERT's detection research priorities.
