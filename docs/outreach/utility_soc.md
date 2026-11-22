# Outreach: Utility SOC Team Lead

**To:** Grid Security / SOC Team Lead (utility)
**Subject:** Inline DNP3 Threat Detection — Tamper-Evident Log, 71 µs Decision Time

---

We built a threat detection tool designed for utility SOC environments where two things matter: speed and defensible records.

**Decision time:** 71 microseconds end-to-end (median), well under the 17 ms PMU reporting interval. It can run inline without affecting grid telemetry.

**Audit trail that holds up:** Every decision is hash-chained and cryptographically signed. If you face a FERC enforcement action or an after-action review, the log is tamper-evident — an altered record breaks the chain. That is verifiable, not just claimed.

**Tamper protection:** If the detection kernel is modified between deployments, the gate catches it at startup and refuses to operate. You will not get silent degradation or a misconfigured sensor that appears healthy.

**Detection rate:** 99.11% on DNP3 attack traffic across 9 attack types in independent testing.

We are actively seeking feedback from operational SOC teams before broader deployment. If this is worth a 30-minute call, we are available.
