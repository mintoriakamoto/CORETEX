# CORETEX Grid Interlock: Competitive Landscape Analysis

*ICS/OT Intrusion Detection — Verifiability, Auditability, and Formal Guarantees*

---

## Executive Summary

The ICS/OT security market is dominated by five platforms — Dragos, Claroty, Nozomi Networks, Tenable OT Security, and Microsoft Defender for IoT — each delivering substantial value in asset discovery, protocol-aware anomaly detection, and threat intelligence. What none of them provides is a verifiable detection record: a chain of custody from raw packet to verdict that an independent auditor, a regulator, or an opposing counsel can cryptographically confirm was not altered after the fact. CORETEX Grid Interlock occupies a distinct position not because it claims superior detection accuracy (a figure no competitor publishes in a reproducible form) but because it is the only product in this category whose decisions are (a) made by a formally verified fail-closed gate, (b) logged in a hash-chained, Ed25519-signed decision journal, and (c) benchmarked on a CC-licensed public dataset whose results any evaluator can reproduce without vendor involvement.

This matters acutely for U.S. bulk-power-system operators subject to FERC jurisdiction. FERC's Critical Infrastructure Protection (CIP) reliability standards — and the enforcement patterns documented in the agency's annual "Lessons Learned" audit reports — make clear that evidentiary integrity is a first-order requirement: logs must be tamper-evident, detection decisions must be attributable, and audit artifacts must be producible on demand. Existing products generate logs, but no existing product generates a *cryptographically tamper-evident decision log* that an external party can verify without trusting the vendor's infrastructure. CORETEX Grid Interlock was designed from the start to close that gap.

---

## Comparison Table

| Capability | Dragos Platform | Claroty CTD | Nozomi Guardian | Tenable OT Security | Microsoft Defender for IoT | **CORETEX Grid Interlock** |
|---|---|---|---|---|---|---|
| Formal verification (Coq or equivalent) | No | No | No | No | No | **Yes — fail-closed gate** |
| Cryptographic hash-chained decision log | No | No | No | No | No | **Yes — Ed25519-signed** |
| Published accuracy on reproducible benchmark | No | No | No | No | No (MITRE ATT&CK coverage only) | **Yes — CC-licensed dataset** |
| Open / inspectable detection kernel | No (proprietary) | No (proprietary) | No (proprietary) | No (proprietary) | No (proprietary) | **Yes — auditable state machine** |
| Sub-millisecond detection latency published | No | No | No | No | No | **Yes — deterministic bounded** |

*All "No" entries reflect the absence of publicly available documentation for each capability as of the date of this analysis. Absence of documentation does not necessarily imply absence of internal capability; it means no independent verification is possible.*

---

## Competitor Profiles

### Dragos Platform

Dragos is the most specialized of the five competitors, purpose-built for industrial cybersecurity with deep OT protocol coverage and a threat intelligence operation (Dragos WorldView) staffed by former ICS-focused government analysts. The platform excels at behavior-based detection mapped to the ICS-specific MITRE ATT&CK for ICS framework and provides meaningful hunt and investigation tooling that IT-centric vendors lack. Dragos earned top scores in the Forrester OT Security Wave and is widely regarded as the detection-depth leader in the category.

Where CORETEX differs: Dragos does not publish detection accuracy numbers on any reproducible benchmark, does not provide a cryptographic audit trail of individual detection decisions, and its detection engine is not inspectable by customers or regulators. Dragos provides logs, but those logs are conventional syslog-style records with no tamper-evidence mechanism that an external auditor can verify without trusting Dragos's infrastructure. For a utility facing a FERC enforcement proceeding, "Dragos says the alert fired at this time" is an assertion, not a verifiable fact.

### Claroty Continuous Threat Detection (CTD)

Claroty's CTD is a network-based passive detection product that covers both OT and enterprise IT assets, making it well-suited for converged IT/OT environments. Its Team82 research group regularly publishes vulnerability disclosures that demonstrate deep protocol-level expertise. Claroty has invested significantly in public-sector go-to-market, including FedRAMP authorization pursuit and several DHS/CISA partnerships, which gives it strong positioning in U.S. government accounts.

Where CORETEX differs: Claroty's detection engine is a proprietary black box. The datasheet for CTD (available publicly on Claroty's website) describes detection categories but provides no accuracy metrics, no false-positive rate baseline, and no independent benchmark. The product generates alerts and logs, but the decision process that produces each alert is not auditable beyond the alert itself. There is no mechanism for a customer, auditor, or regulator to verify that the alert log was not modified after generation.

### Nozomi Networks Guardian

Nozomi Networks offers one of the most mature OT network monitoring platforms available, with strong passive asset discovery, Purdue model topology visualization, and a hybrid detection approach that combines signature-based rules with machine-learning anomaly detection. Guardian is widely deployed in energy, water, and manufacturing verticals and has an active OEM relationship with GE Vernova for specialized power-grid variants. Nozomi has published blog content on its anomaly detection methodology, providing more transparency than most competitors on how its behavioral baselines are constructed.

Where CORETEX differs: Nozomi's additional transparency is methodological, not evidentiary. It describes how its models work in general terms but publishes no accuracy numbers on a named, reproducible dataset, and there is no mechanism for a customer to verify a specific detection decision from first principles. The Guardian appliance produces standard log output with no cryptographic integrity guarantee. Nozomi does not claim and cannot provide formal verification of any component of its detection pipeline.

### Tenable OT Security (formerly Indegy)

Tenable OT Security benefits from Tenable's enterprise vulnerability management heritage, offering a combined OT asset inventory and risk-scoring capability that integrates with Tenable.sc and Tenable One. Its strength is in asset-based risk quantification — translating OT exposure into a posture score that maps to IT vulnerability management workflows — rather than deep behavioral anomaly detection. The product supports NERC CIP compliance reporting workflows and has explicit documentation for CIP-015 (internal network security monitoring) alignment.

Where CORETEX differs: Tenable's compliance focus is real but it is compliance-reporting, not compliance-evidence. The platform can generate reports asserting what was detected, but those reports are only as trustworthy as the system that generated them. There is no cryptographic chain linking a raw network event to a reported finding in a form that survives vendor infrastructure compromise or insider modification. Tenable also does not publish detection accuracy numbers or subject its detection logic to independent verification.

### Microsoft Defender for IoT

Microsoft Defender for IoT (formerly Azure Defender for IoT, based on the acquired CyberX technology) has the broadest ecosystem integration of any product in this comparison, connecting OT visibility into Microsoft Sentinel, Defender XDR, and the broader Azure security stack. Microsoft scored highest in threat visibility coverage for MITRE ATT&CK ICS techniques in a 2021 MITRE Engenuity evaluation — the closest any competitor has come to a third-party accuracy benchmark, though that evaluation covered a specific scenario set rather than a general detection accuracy rate. For organizations already invested in the Microsoft security ecosystem, the SIEM integration story is unmatched.

Where CORETEX differs: The MITRE Engenuity result is a coverage evaluation against a fixed scenario set, not a reproducible accuracy benchmark on an open dataset. Microsoft does not publish false-positive rates, does not provide a cryptographic audit trail of detection decisions, and the detection engine is not inspectable. Additionally, Defender for IoT's cloud-connected architecture raises data-residency and air-gap concerns for some critical infrastructure operators, particularly those subject to DOE or DoD data handling requirements. No component of the detection pipeline has been formally verified.

---

## Differentiation Statement

**CORETEX Grid Interlock is the only ICS intrusion detector with:**

**(a) A formally verified fail-closed gate.** The detection gate that determines whether traffic is passed or blocked is specified and verified using formal methods, providing mathematical proof that the gate cannot be coerced into a fail-open state by malformed input or state corruption. No competitor has published a formal proof of any component of their detection pipeline.

**(b) A cryptographic hash-chained Ed25519-signed decision log.** Every detection decision — pass or block, with its input state, timestamp, and rule identifier — is appended to a append-only log whose entries are individually signed and chained. The log cannot be modified, reordered, or selectively deleted without detection. This is not a syslog; it is an evidentiary record of the same character as a blockchain ledger or a Certificate Transparency log.

**(c) A reproducible, publicly verifiable accuracy benchmark on a CC-licensed dataset.** CORETEX publishes its detection accuracy numbers against a named, Creative Commons-licensed dataset that any evaluator — a customer, a regulator, an academic, or a competing vendor — can download and run independently. The benchmark is not a scenario coverage count; it is a false-positive rate and false-negative rate on real traffic.

### The FERC Enforcement Angle

FERC's CIP reliability audits, documented in the agency's annual Lessons Learned reports, have consistently flagged inadequate log integrity as an audit finding. The 2025 and 2026 Lessons Learned reports published by FERC's Office of Electric Reliability identify log retention, log completeness, and log tamper-evidence as recurring deficiency areas. When a utility faces a FERC enforcement action, the standard of evidence is not "the system said so" — it is "here is a verifiable record showing what the system detected, when, and that the record has not been altered." Existing OT security products cannot produce that record. CORETEX Grid Interlock was designed specifically to produce it.

For a bulk-power-system operator, this is not a marginal advantage. It is the difference between having a defensible evidentiary record for regulators and having log files that an enforcement attorney can challenge as potentially altered.

---

*Analysis current as of November 2026. All competitor capability assessments are based on publicly available product documentation, datasheets, and marketing materials. Absence of a published capability does not constitute a claim that the capability does not exist internally.*

*Sources consulted: [Dragos Forrester OT Wave](https://www.dragos.com/blog/industry-news/dragos-platform-earns-high-scores-forrester-ot-security-wave/), [Claroty CTD Datasheet](https://web-assets.claroty.com/resource-downloads/ctd-ds.pdf), [Nozomi Guardian Docs](https://technicaldocs.nozominetworks.com/products/guardian/topics/intro/c_guardian.html), [Tenable NERC CIP guidance](https://www.tenable.com/blog/strengthening-industrial-network-security-how-to-achieve-nerc-cip-015-compliance-with-tenable), [Microsoft MITRE ATT&CK ICS coverage](https://techcommunity.microsoft.com/t5/microsoft-defender-for-iot-blog/public-preview-announcement-ot-enabled-soc-with-microsoft/ba-p/3643826), [FERC CIP Lessons Learned 2025](https://www.ferc.gov/sites/default/files/2025-10/25._Lessons%20Learned_1014%201.pdf), [FERC CIP Lessons Learned 2026](https://www.ferc.gov/sites/default/files/2026-10/26_Lessons%20Learned_1014_1000.pdf), [Industrial Defender FERC 2025 analysis](https://www.industrialdefender.com/blog/fercs-2025-lessons-learned-direct-insights-from-commission-led-cip-audits).*
