# SBIR/STTR Funding Opportunities — CORETEX Grid Interlock

*Prepared November 22, 2026. All deadlines and URLs verified against live solicitation pages.*

---

## Top 3 Matching Solicitations

### 1. DOE CESER — FY26 Fall SBIR/STTR Phase I

| Field | Detail |
|---|---|
| **Agency** | U.S. Department of Energy, Office of Cybersecurity, Energy Security, and Emergency Response (CESER) |
| **Program** | FY26 Fall Opportunity — Phase I |
| **Deadline** | December 16, 2026 at 2:00 PM ET |
| **Submit via** | https://sbir-sttr.connectwerx.org/ (DOE SBIR/STTR Application Hub, AMP portal) |
| **Program page** | https://www.energy.gov/technologycommercialization/articles/energy-department-announces-fall-2026-sbirsttr-phase-i-topics |
| **Topic numbers** | Assigned inside AMP portal; topics span grid innovation and cybersecurity (log in to review CESER-sponsored topics) |
| **Award potential** | Phase I entry; pathway to $200M+ program |

**Why CORETEX matches:** CESER's FY26 priority list explicitly names "cybersecurity" and "grid innovation" as topic areas, and CESER has funded ICS/SCADA detection projects annually since 2018. CORETEX Grid Interlock addresses the technology gap CESER articulates across multiple award cycles: an inline, real-time ICS attack detector that produces a tamper-evident audit trail suitable for regulatory and incident-response use. The compiled integer decision forest runs at 71.75 µs p50 — well inside the 17 ms PMU reporting interval — meaning it can gate traffic without disrupting grid operations. The Coq-verified fail-closed property and SHA-256 hash-chained, Ed25519-signed audit log directly support CESER's stated need for "tools and technologies that strengthen the cybersecurity posture" of energy infrastructure. CESER has historically funded small businesses at the intersection of AI/ML and OT security; CORETEX's approach (a formally verified, spec-exact integer kernel) is technically differentiated from prior awards based on ML classifiers without verification.

---

### 2. DHS S&T / CISA — Annual SBIR Solicitation FY27

| Field | Detail |
|---|---|
| **Agency** | Department of Homeland Security, Science and Technology Directorate; topics written by CISA |
| **Program** | DHS SBIR Annual Solicitation FY27 |
| **Pre-solicitation opens** | December 10, 2026 |
| **Full solicitation** | Expected December 2026 / January 2027 (annual cycle; historically released in December) |
| **Portal** | https://oip.dhs.gov/sbir/public |
| **Program page** | https://www.dhs.gov/science-and-technology/sbir |
| **Anticipated topic areas** | ICS/OT cybersecurity, network anomaly detection, automated incident response |
| **Typical Phase I award** | $150,000–$200,000 |

**Why CORETEX matches:** DHS SBIR is one of the few federal programs that explicitly funds both IT and OT sides of the cybersecurity problem, and CISA writes topics around critical infrastructure protection that closely mirror what CORETEX delivers. CISA's ICS training portfolio and stated R&D priorities center on anomaly detection and isolation of industrial protocol attacks — the exact threat class (DNP3 DISABLE_UNSOLICITED, STOP_APPLICATION, COLD_RESTART, and six other classes) that CORETEX's detector addresses at 99.11% accuracy across 1,026,137 validated rows. The cryptographic audit log satisfies the chain-of-custody requirement that CISA needs for post-incident forensics across critical infrastructure. Because DHS SBIR topics are written by CISA program managers against specific technology gaps, the applicant who monitors the pre-solicitation (opening December 10, 2026) and responds to the Q&A period gains significant proposal advantage. The solicitation is not yet open; proposal readiness work should begin now.

---

### 3. Army SBIR — Open Solicitation (AOS) — Cybersecurity / Network Defense

| Field | Detail |
|---|---|
| **Agency** | U.S. Army, Army SBIR/STTR Program |
| **Program** | Army Open Solicitation (AOS) — rolling, perpetual |
| **SAM.gov notice** | https://sam.gov/opp/e486c3a09b594cba8c1e1b06d23aef4a/view |
| **Submit via** | https://www.dodsbirsttr.mil/submissions/login (DSIP Portal) |
| **Program page** | https://armysbir.army.mil/ |
| **Mechanism** | Army issues Calls for Solution under the AOS for specific requirements; also accepts DP2 proposals with demonstrated Phase I equivalent |
| **Award potential** | Up to $2M (DP2); standard Phase I up to $250K |

**Why CORETEX matches — with special emphasis:** The Army Open Solicitation is the highest-priority vehicle for Cook Labs AI because the founder is active-duty U.S. Army. That relationship provides unique insight into Army operational technology cybersecurity requirements, including protection of Defense Critical Energy Infrastructure (DCEI) — installations that depend on the same DNP3-controlled substations and Modbus-based generation equipment that CORETEX targets. The Army's Project Linchpin AI marketplace explicitly seeks AI models for anomaly detection that transition to IL5 environments; a formally verified, Coq-proven, Ed25519-signed decision engine is a credibility signal that most AI proposals cannot match. The Army AOS issues new Calls for Solution on a rolling basis, and cybersecurity / network defense requirements appear regularly. Monitoring new Calls and responding with CORETEX — framed around detection of cyber threats to Army installation ICS infrastructure — is a direct-path strategy. Additionally, the Army SBIR program accepts Direct-to-Phase-II proposals when Phase I equivalent evidence exists; the CORETEX repository (99.11% DNP3 accuracy, 0 spec mismatches on 1,026,137 rows, Coq proof, latency benchmarks) constitutes precisely that evidence.

---

## Notes on DARPA RADICS

DARPA's Rapid Attack Detection, Isolation and Characterization Systems (RADICS) program concluded its research phase approximately 2019–2020. It is not an active solicitation vehicle. DARPA does publish an ongoing DoW SBIR 2026 BAA (annual, multiple releases), and CORETEX's formally verified isolation gate is conceptually aligned with RADICS's isolation-and-characterization mission. If DARPA reissues grid-cybersecurity topics under the DoW SBIR BAA or a new program, CORETEX is well-positioned — but no open RADICS topic exists as of this writing.

*Monitor: https://www.darpa.mil/work-with-us/communities/small-business/sbir-sttr-topics for new DoW SBIR releases.*
