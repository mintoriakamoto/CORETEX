---
name: dataset_gaps
description: ICS/SCADA datasets with command-level labels; gap analysis vs MSU/ORNL
sources: [cowork]
---

## What we need

The MSU/ORNL power system dataset (used in CORETEX's current trip checker) logs relay events, but relay log entries fire only 3-5% of the time in both normal-fault and attack scenarios, giving no statistical separation. What we need is a dataset where the command layer is explicitly captured and labeled: Modbus write-coil / force-output packets, DNP3 Operate/Direct-Operate messages, or relay TRIP commands that can be traced to a human operator vs. a software attacker. The ground truth label must distinguish attack-induced trips from natural-fault trips — not just flag "something happened." No existing public dataset fully satisfies this requirement for a power-substation relay context, but several come close enough to be worth evaluating.

## Candidates

| Name | URL | License | Command-level labels? | Notes |
|------|-----|---------|----------------------|-------|
| MSU/ORNL Power System Dataset (3-class) | http://www.ece.uah.edu/~thm0009/icsdatasets/ | Academic free use | Partial — relay log included but fires 3-5% across all classes | Synchrophasor + Snort + control-panel + relay logs. 37 features. Labels: Normal / Disturbance / Attack. Relay feature is present but nearly constant; insufficient separation. This is the dataset CORETEX already uses. |
| MSU-PWR (via VictoKu1/IndustrialControlSystemCyberAttackDetectingCourse) | https://github.com/VictoKu1/IndustrialControlSystemCyberAttackDetectingCourse | MIT (course wrapper); original data: academic | Same as above — derived from MSU/ORNL | Reformatted version of same dataset. No new command-layer signals. |
| CIC Modbus Dataset 2023 | https://www.unb.ca/cic/datasets/modbus-2023.html | Redistributable with citation | YES — per-packet attack logs (CSV) timestamped to ms, matched to PCAP; attack types include false data injection, stacking Modbus frames, brute-force write, compromised HMI | Substation simulation (IED + SCADA HMI in Docker). Attack log timestamps match PCAP. Covers compromised-IED and compromised-SCADA scenarios. Download: http://cicresearch.ca/CICDataset/CICModbusDataset2023/ — does NOT include real relay trip logic, but write commands (function code 05/06/15/16) are present in PCAP and labeled. |
| DNP3 Intrusion Detection Dataset (Radoglou-Grammatikis) | https://zenodo.org/records/7348493 (also IEEE Dataport) | CC-BY (Zenodo) | YES — 9 labeled DNP3 attack types including unauthorized commands (Operate, Direct-Operate) and DoS; PCAP + CSV flow stats | Developed under EU ELECTRON project. Attacks specifically target DNP3 Disable Unsolicited Responses, unauthorized CROB (Control Relay Output Block) commands, and replay. CROB is the exact field-command that trips a relay. Best match for command-level detection. |
| Ukraine 2015 (BlackEnergy/Industroyer) | No public PCAP or event-log dataset exists | N/A — classified / proprietary | NO public data | SANS/E-ISAC wrote the definitive post-mortem (nsarchive.gwu.edu); INL CyOTE has a Precursor Analysis Report (cyote.inl.gov). The actual Modbus/DNP3 captures from the Ukrainian substations were never released publicly. The attack used serial-to-Ethernet converters running custom Modbus RTU; no network PCAP exists in the public domain. |
| INL CyOTE Insights | https://cyote.inl.gov/tools/cyote-insights/ | Open (web dashboard + 27 PAR PDFs) | NO raw traffic data | 27 Precursor Analysis Reports covering real OT incidents including Ukraine 2015 and Thyssenkrupp. MITRE ATT&CK for ICS mapped. Useful for attack-pattern reference but provides no labeled packet captures or event logs. |
| SWaT (Secure Water Treatment, iTrust Singapore) | https://itrust.sutd.edu.sg/itrust-labs_datasets/dataset_info/ (requires registration) | Academic — requires data-sharing agreement | NO — sensor readings only | 11 days normal + 4 days with 36 labeled attacks. Labels are binary (0/1) on sensor/actuator time-series. No protocol-level command captures. Attacks are actuator manipulation but not modeled at Modbus packet level. Not useful for command-injection detection. |
| BATADAL (Battle of the Attack Detection Algorithms) | https://www.batadal.net/ | Open | NO — sensor readings only | Water distribution system (EPANET simulation). 7 attack scenarios labeled in sensor data. No command-layer captures. Same limitation as SWaT. |
| HAI (HIL-based Augmented ICS) | https://github.com/icsdataset/hai or https://www.kaggle.com/datasets/icsdataset/hai-security-dataset | CC BY-SA 4.0 | Partial — per-attack-target metadata from HAI 22.04+; attack_P1/P2/P3 labels per process | Boiler + turbine + water-treatment HIL testbed. HAI 23.05 has 86 data points/sec with 52 attack scenarios. Labels identify which process was attacked but do NOT capture the Modbus/DNP3 command that triggered the attack. Stealthy multi-loop attacks included. Could be useful for process-anomaly baseline; not for command-layer detection. |
| WUSTL-IIOT-2018 | https://www.cse.wustl.edu/~jain/iiot/index.html | Academic | Partial — labeled normal vs. attack per row; Modbus enumeration attacks included | Each row classified as normal or attack. Covers Modbus reconnaissance/enumeration. Does not include relay trip or actuator-override scenarios. |
| Lemay SCADA Dataset (Usenix CSET 2016) | Paper: https://www.usenix.org/conference/cset16/workshop-program/presentation/lemay; data distributed on request | Academic | YES — includes control logic injection scenarios; Modbus traffic with exploit/command scenarios | SCADA sandbox with Modbus traffic. Labeled exploit and command datasets documented. "Control logic injection attack datasets" explicitly listed. Access requires contacting authors. |
| ICS-Security-Tools Control Logic Attack Dataset (ITI/UIUC) | https://github.com/ITI/ICS-Security-Tools/blob/master/pcaps/README.md | Open (GitHub) | YES — training datasets of normal behavior, traditional control logic injection attacks, new attack variants | PCAP files, explicitly includes control logic injection. This may contain the closest analog to command-injection labeling available publicly. Worth downloading immediately. |
| Real-World Power Grid Oscillograms (Evdakov et al. 2026) | https://pmc.ncbi.nlm.nih.gov/articles/PMC12916754/ | Academic (PMC open access) | Partial — fault events labeled; relay protection actions logged | Real oscillograms from electrical power grids. Focus is fault detection and relay protection ML, not attack classification. Useful for modeling normal relay behavior baseline (what a natural trip looks like vs. injected trip). |

## Recommendation

**Try next: DNP3 Intrusion Detection Dataset (Zenodo) + ITI/UIUC Control Logic Attack Dataset (GitHub)**

The DNP3 dataset is the strongest candidate because it explicitly labels Control Relay Output Block (CROB) commands — the exact DNP3 application-layer message that trips a relay. CROB Operate and Direct-Operate function codes (FC 3, 4) are what an Industroyer-style attacker issues to open breakers. The dataset provides labeled PCAP + CSV flow stats, is available on Zenodo under CC-BY with no access barrier, and covers 9 attack types including unauthorized commands.

The ITI/UIUC pcaps on GitHub are the second priority: they explicitly document control logic injection attacks, the closest Modbus analog to DNP3 CROB injection. These are free to download immediately.

Both should be used together to construct a training corpus that teaches the CORETEX trip checker what an injected command looks like at the protocol level (payload content, function code, initiating address, timing relative to preceding read cycle) rather than relying on relay log entries that fire identically for faults and attacks.

**Why the others fall short:**
- Ukraine 2015: No public PCAP exists. The substations used serial Modbus RTU over dial-up, and captures were never released.
- INL: Analytical reports only, no raw data.
- SWaT / BATADAL / WUSTL-IIOT: Sensor time-series only; no protocol command layer.
- HAI: Best available process-level dataset, but attack labels are on sensor readings not on the command that caused them.
- MSU/ORNL (current): Relay log nearly constant; insufficient class separation as already confirmed.

**Longer path:** Contact the ORNL team (Justin Beaver / Raymond Borges) directly about releasing the raw relay event logs that underlie the MSU/ORNL dataset. The published dataset is a feature-engineered summary; the raw logs may have per-command entries that were dropped during preprocessing.
