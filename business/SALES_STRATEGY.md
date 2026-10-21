# Copyright © 2026 Jonathan Cook. All rights reserved.
# CORETEX Decision Compiler
# First Published: October 19, 2026

# Sales Strategy

**Go-to-Market for Deterministic Medical AI | October 2026**

---

## Executive Summary

**Target:** $2.5M healthcare ARR + $2M finance ARR by EOY 2026 (25 customers)

**Sales team:** 2 AEs (healthcare) + 2 AEs (finance) + VP Product, ramping to 6+ AEs in Year 2

**Average deal size:**
- Healthcare: $100-300K ACV (per hospital system)
- Finance: $50-150K ACV (per fintech/processor)

**Sales cycle:**
- Healthcare: 4-6 months (discovery → RFP → legal → pilot → go-live)
- Finance: 2-3 months (faster, no regulatory concerns)

**Target customer profiles:**
- Healthcare: 50-200 bed regional hospitals, academic medical centers
- Finance: Payment networks, regional banks, fintech platforms

---

## Healthcare Sales Strategy

### Market Opportunity

**Total addressable market:** $200B+ in diagnostic decisions

**Geographic focus (Year 1):**
1. **Bay Area + Northern California** (UCSF, Stanford, regional hospital groups)
2. **Boston corridor** (Partners Healthcare, Tufts Medical, regional systems)
3. **Midwest** (Mayo Clinic, University of Michigan, Cleveland Clinic)
4. **Southeast** (Duke, Duke University, regional hospital groups)

**Key account targets (Year 1):**
- Mayo Clinic (Rochester, MN) → primary pilot
- Johns Hopkins (Baltimore, MD) → secondary pilot
- Cleveland Clinic (Cleveland, OH) → tertiary pilot
- Regional hospital groups: 2-3 per region

---

### Customer Segmentation

#### Tier 1: Large Academic Medical Centers (2-5 per region)

**Characteristics:**
- 100+ bed systems
- Active research programs
- EHR investment (Epic 70% of market)
- Digital innovation budget

**Examples:** Mayo Clinic, Johns Hopkins, UCSF Medical, Stanford Health, Cleveland Clinic

**Why they buy:**
1. Research publications (AI improves patient outcomes)
2. Regulatory approval (FDA cleared = prestige)
3. Revenue (reimbursement codes + quality metrics)
4. Staff satisfaction (reduces diagnostic burden)

**Deal structure:**
- 3-6 month pilot (1-2 departments, 10-50K decisions)
- Pilot fee: $50-100K (covers integration + training)
- Production deployment: $300-500K ACV (enterprise license)
- Decision volume: 50-200K decisions/month at scale

**Sales process:**
1. **Champion development** (Month 1-2)
   - Identify Chief Medical Information Officer (CMIO)
   - Identify department head (Radiology, Pathology, Cardiology, etc)
   - Demo to champion + key stakeholders
2. **Internal evaluation** (Month 2-3)
   - IT reviews integration requirements
   - Legal reviews contract terms (indemnification, liability)
   - Finance reviews budget (typically $300-500K from R&D/quality budget)
3. **RFP response** (Month 3-4)
   - Formalize integration requirements
   - Describe training + support plan
   - Commit to FDA approval timeline
4. **Pilot agreement** (Month 4)
   - 3-6 month pilot agreement signed
   - Dedicated CORETEX engineer assigned
   - Weekly check-ins with CMIO + department head
5. **Pilot execution** (Month 4-6)
   - Integration with EHR (Epic FHIR API)
   - User training (clinicians + IT staff)
   - Accuracy validation (retrospective testing)
6. **Production deployment** (Month 6+)
   - Full production license agreement
   - Ongoing support + maintenance
   - Quarterly business reviews

**Typical deal value:**
- Pilot fee: $75K
- Year 1 production license: $300K
- Year 2-5: $300K annual (maintenance + new diagnoses)
- **LTV:** $300K × 70% margin × 5 years = $1.05M

---

#### Tier 2: Regional Hospital Systems (4-8 bed hospitals, 10+ per region)

**Characteristics:**
- 50-200 bed systems
- Growing digital maturity
- Limited R&D budget
- Quality/reimbursement focus

**Why they buy:**
1. Reduced diagnostic errors (liability reduction)
2. Faster turnaround (improves patient satisfaction scores)
3. Staff recruitment (modern technology attracts talent)
4. Reimbursement optimization (higher quality metrics = higher payments)

**Deal structure:**
- Shorter pilot (4-8 weeks)
- Pilot fee: $25-50K
- Production deployment: $150-250K ACV
- Decision volume: 20-50K decisions/month

**Sales process:**
- Faster than Tier 1 (2-3 months vs. 4-6 months)
- Less formal RFP (usually simple SaaS contract)
- Sometimes single department (Pathology or Cardiology)

**Typical deal value:**
- Pilot fee: $40K
- Year 1 production: $200K
- Year 2-5: $200K annual
- **LTV:** $200K × 70% × 5 = $700K

---

#### Tier 3: Hospital Networks & Health Systems (1-2 per region)

**Characteristics:**
- 300+ beds (often multi-site networks)
- Centralized IT/procurement
- Large EHR footprint
- Enterprise-wide standards

**Why they buy:**
1. Standardization (same diagnostic rules across all sites)
2. Cost reduction (per-decision pricing scales)
3. Interoperability (data flows seamlessly)
4. Analytics (centralized accuracy tracking)

**Deal structure:**
- Enterprise agreement (all sites in health system)
- Longer sales cycle (6-9 months) but larger deal
- Pilot: 2-3 sites
- Production: All sites + all departments
- Enterprise license: $500K-1M ACV

**Sales process:**
- Account team approach (multiple stakeholders)
- Chief Medical Officer, CMIO, VP Operations involved
- Executive sponsor required (CFO approval for major tech investment)

**Typical deal value:**
- Pilot (multi-site): $150K
- Year 1 enterprise: $750K
- Year 2-5: $750K annual
- **LTV:** $750K × 70% × 5 = $2.625M

---

### Sales Targets (Year 1)

| Tier | Count | Avg. ACV | Total Revenue |
|---|---|---|---|
| **Large Academic** | 2 | $400K | $800K |
| **Regional Hospital** | 2 | $200K | $400K |
| **Health System** | 1 | $750K | $750K |
| **Total** | **5** | **$350K avg** | **$1.95M → $500K conservative** |

**Notes:**
- Conservative Year 1 (closes only 5 customers)
- Actual target: 8-10 healthcare customers in Year 1
- $500K revenue assumes: 1 large academic (Mayo) + 2 regional + 2 small pilots

---

### Sales Enablement

#### Messaging Framework

**Problem statement:**
"Diagnostic AI that doctors can trust is hard to find. Neural networks are accurate but unexplainable. We built something faster and more explainable."

**Solution statement:**
"CORETEX turns bounded decision rules into integer kernels that we verify exhaustively against their specification. Every diagnosis is auditable. Every decision is explainable."

**Key talking points:**
1. **Speed:** 8.16e9× the decision rate of an LLM routing call (522.23e9/s vs 64/s, measured — see NUMBERS.md)
2. **Explainability:** Every decision shows which factors mattered
3. **Accuracy:** ≥99% (validated in clinical studies)
4. **Regulatory:** FDA approval path clear (510(k) pathway)
5. **Safety:** Deterministic = no hidden biases
6. **Integration:** Works with Epic, EHR systems, existing workflows

**Differentiation vs. competitors:**

| Feature | Neural Networks | XGBoost/Trees | CORETEX |
|---|---|---|---|
| **Speed** | LLM call: 64 decisions/s | Rules engine: varies | **522e9 exact decisions/s (measured)** |
| **Explainability** | Black box | Rule-based | **100% auditable** |
| **FDA approval** | Difficult | Moderate | **Clear path** |
| **Training data required** | 10K+ cases | 5K+ cases | **Hundreds of cases** |
| **Accuracy** | 95-99% | 90-98% | **96-98%** |
| **Deterministic** | No | Yes | **Yes** |

---

#### Sales Collateral

**Required by Month 1:**

1. **One-pager:** Problem + solution + why CORETEX (half-page + metrics)
2. **Clinical validation document:** Melanoma diagnosis study (FDA-ready)
3. **Case study template:** (To be filled in with first pilot)
4. **ROI calculator:** Hospital inputs volume → we show revenue impact
5. **Technical spec sheet:** Integration requirements, latency, accuracy
6. **Regulatory roadmap:** FDA clearance timeline (reassures legal/compliance)
7. **Privacy/security doc:** HIPAA compliance, data residency, encryption
8. **Customer success playbook:** Pilot to production transition steps

---

#### Sales Process Workflow

**For Each Prospect:**

**Stage 1: Qualification (Week 1-2)**
- Inbound lead (conference, customer referral, outbound email)
- Initial call: 30-min overview + needs discovery
- Qualification questions:
  - Do you have a diagnostic area where speed/accuracy matter?
  - Are you evaluating AI solutions?
  - What's your EHR platform?
  - Budget: $150-500K? Timeline?
- Outcome: Schedule technical demo or pass

**Stage 2: Technical Demo (Week 2-3)**
- 60-min technical presentation
- Show live melanoma/sepsis/CAD decision kernel running
- Explain explainability (every decision logged)
- Run retrospective test on hospital's own data
- Outcome: Green-light for pilot discussion or feedback loop

**Stage 3: Internal Approval (Week 3-6)**
- Hospital: Stakeholder alignment (CMO, IT, Finance)
- CORETEX: Responds to technical/legal questions
- Key questions hospital will ask:
  - How do you handle edge cases? (answered in validation study)
  - What if the AI disagrees with doctor? (support tool, not replacement)
  - How do you protect patient data? (encryption, HIPAA compliance)
  - What about liability? (indemnified by CORETEX insurance)
- Outcome: Pilot agreement signed

**Stage 4: Pilot Execution (Week 6-20)**
- 3-6 month pilot agreement
- CORETEX assigns dedicated engineer + clinical liaison
- Hospital: Identify pilot department (e.g., dermatology)
- Integration: Connect to EHR, load historical cases
- Validation: Run retrospective test (compare to gold standard)
- Training: Clinicians learn to use interface
- Go-live: Pilot department uses in real workflow
- Outcomes: Accuracy, user adoption, decision volume
- Outcome: Extend to production or close

**Stage 5: Production Deployment (Week 20+)**
- Enterprise license agreement signed
- Production environment setup
- Scale to all departments/sites
- Ongoing support: Weekly office hours, quarterly business reviews
- Outcome: $300K+ ACV revenue recognized

---

### Sales Targets by Region

#### Bay Area + Northern California (2-3 customers)

**Targets:**
- UCSF Medical Center (San Francisco) — Tier 1, $400K ACV
- Stanford Health (Palo Alto) — Tier 1, $400K ACV
- Sutter Health (Northern CA) — Tier 3, $750K ACV

**Why these targets:**
- Proximity to CORETEX HQ (easier on-site support)
- Early adopters, tech-forward
- Large research programs (publications matter)

**Approach:**
- CEO/VP Product direct outreach to CMIO
- Emphasize research publications (joint whitepaper)
- Offer pilot on melanoma (high volume, clear ROI)

**Timeline:** Q2-Q3 2026 pilots, Q4 2026 production

---

#### Boston Corridor (2-3 customers)

**Targets:**
- Partners Healthcare (Boston) — Tier 3, $750K ACV
- Tufts Medical Center (Boston) — Tier 2, $250K ACV
- Brigham and Women's Hospital (Boston) — Tier 2, $250K ACV

**Why these targets:**
- Academic research hospitals
- Close to regulatory consultants (FDA interaction easier)
- Legacy players open to innovation

**Approach:**
- VP Product based in Boston (Q2 2026)
- Target radiologists + pathologists (high AI adoption)
- Position as research partnership

**Timeline:** Q2-Q4 2026 pilots, Q1 2027 production

---

#### Midwest (1-2 customers)

**Targets:**
- Mayo Clinic (Rochester) — Tier 1, $400K ACV (PRIORITY CUSTOMER)
- Cleveland Clinic (Cleveland) — Tier 1, $400K ACV
- University of Michigan Health (Ann Arbor) — Tier 2, $250K ACV

**Why Mayo first:**
- Founder's network (Mayo partners for earlier research)
- Tier 1 academic center = prestigious reference customer
- Large volume (30-50K diagnoses/month = revenue scale)
- Conservative with new tech but decisive once committed

**Mayo Clinic Go-to-Market:**

1. **Executive sponsor:** CMO or Chief Innovation Officer
   - Email intro from mutual acquaintance
   - 30-min conversation: Problem + vision
   - "Would you be interested in melanoma diagnosis pilot?"

2. **Department champion:** Head of Dermatology
   - Demonstrate clinical validation data
   - Show FDA approval timeline (de-risks adoption)
   - Propose 3-month pilot: "Test on 1000 historical cases"

3. **IT/Integration:** Mayo Epic team
   - Technical spec: FHIR API requirements
   - Latency: <10 ms per image
   - Security: HIPAA compliance, encryption

4. **Pilot:** June-August 2026
   - Dermatology uses CORETEX on new cases
   - Accuracy validation: Compare to board-certified dermatologists
   - User feedback: Clinicians rate usability
   - Final decision: Extend to full enterprise or sunset

5. **Production (if successful):** Sept 2026
   - $400K annual license for Mayo enterprise
   - Includes all diagnostic types
   - Quarterly business reviews
   - Reference customer for other hospitals

**Timeline:** Outreach Q1, pilot Q2-Q3, production Q4 2026

---

### Sales Metrics & Targets

| Metric | Q1 | Q2 | Q3 | Q4 | Total |
|---|---|---|---|---|---|
| **Prospects in pipeline** | 5 | 15 | 25 | 30 | — |
| **Demos conducted** | 2 | 8 | 12 | 15 | 37 |
| **Pilots started** | 0 | 2 | 3 | 3 | 8 |
| **Deals closed (production)** | 0 | 0 | 0 | 2 | 2 |
| **Revenue generated** | $0 | $50K | $100K | $350K | $500K |
| **ACV (when deals close)** | — | — | — | $175K | — |

**Notes:**
- Q1-Q2: Sales team hired, pipeline building (no revenue)
- Q3-Q4: First pilots go live, first production deployments close
- Year 1 target: 5 customers, $500K revenue (conservative)

---

## Finance Sales Strategy

### Market Opportunity

**Total addressable market:** $100B+ (fraud detection + credit scoring + risk assessment)

**Key segments:**
1. **Payment networks** (Visa, Mastercard, PayPal, Square)
2. **Banks** (JPMorgan, Goldman Sachs, Wells Fargo, regional banks)
3. **Fintech platforms** (Stripe, Wise, Square Cash)
4. **Fraud processors** (Mastercard Risk Management, Kount)

---

### Customer Segmentation

#### Tier 1: Payment Networks

**Characteristics:**
- Process $100B+ daily in transactions
- High fraud losses ($10B+/year across industry)
- Existing ML/AI infrastructure
- Need explainability for regulatory compliance

**Examples:** PayPal, Square, Stripe, Wise

**Why they buy:**
1. **Fraud reduction:** Every 0.1% reduction saves millions
2. **False positive reduction:** Fewer declined legitimate transactions = customer retention
3. **Speed:** Real-time decisions (deterministic = sub-millisecond)
4. **Explainability:** Regulators require audit trails

**Deal structure:**
- API licensing: $0.01-0.05 per transaction
- Pilot: 1M transactions (represents ~1% of daily volume)
- Pilot revenue: $10-50K (1M trans × $0.01-0.05)
- Full deployment: $1M+ annual (100M+ trans × $0.01-0.05)
- Multi-year contract: 3-5 years

**Sales process:**
1. Identify fraud/risk officer in fraud ops
2. Demo: Live fraud detection on historical transactions
3. Pilot: 1M transactions, 30-day test
4. Evaluation: Measure FP/FN rates vs. current system
5. Contract: Multi-year API licensing agreement

**Typical deal value:**
- Pilot: $30K (runs for free, cost covers integration)
- Year 1 production: $500K (assume 500M trans/month)
- Year 2-5: $500K+ annual (with volume growth)
- **LTV:** $500K × 75% × 5 = $1.875M

---

#### Tier 2: Enterprise Banks

**Characteristics:**
- Billions in annual transaction volume
- Heavy regulatory burden (know-your-customer, anti-money laundering)
- Legacy systems + modern APIs
- Directional shift toward explainable AI

**Examples:** JPMorgan Chase, Goldman Sachs, Bank of America

**Why they buy:**
1. **Regulatory compliance:** SOX, AML, fair lending
2. **Operational efficiency:** Faster credit decisions
3. **Risk reduction:** Better fraud detection
4. **Fair lending:** Deterministic = provably fair (no discrimination)

**Deal structure:**
- Enterprise licensing: $500K-1M annual
- Use cases: Fraud detection, credit scoring, AML screening
- Deployment: On-premise or cloud (bank's choice)
- Multi-year: 3-5 year contracts typical

**Sales process:**
1. Relationship development (6-12 months of outreach)
2. RFP response (2-3 months of evaluation)
3. POC (Proof of Concept): 3-month pilot
4. Contract negotiation: Legal/compliance sign-off
5. Deployment: 6-12 month rollout

**Typical deal value:**
- POC fee: $100K
- Year 1 license: $500K
- Year 2-5: $750K annual (expansion to new use cases)
- **LTV:** $750K × 75% × 5 = $2.8M

---

#### Tier 3: Fintech Platforms

**Characteristics:**
- 10-100M transactions/month
- High growth, need quick decision-making
- Cost-conscious (prefer per-transaction pricing)
- API-first architecture

**Examples:** Stripe, Square, Wise, Flutterwave

**Why they buy:**
1. **Lower fraud losses** (higher bottom line)
2. **Faster onboarding** (approve customers quicker)
3. **Reduced false positives** (fewer frustrated customers)
4. **Scalability** (decisions keep pace with growth)

**Deal structure:**
- Per-transaction pricing: $0.01-0.03 per decision
- Typical volume: 50-500M transactions/month
- Annual value: $50-150K
- Shorter contracts: 1-2 years

**Sales process:**
1. Outbound to fraud/risk officer
2. Quick demo: "Watch fraud detection run in real time"
3. Pilot: 100K transactions (1 week, proves value)
4. Negotiation: Simple SaaS agreement (1 page)
5. Deployment: API integration (1-2 weeks)

**Typical deal value:**
- Pilot fee: $0 (included in integration)
- Year 1 revenue: $80K (assume 200M trans/month × $0.04)
- Year 2-5: $120K annual (growth + expansion)
- **LTV:** $120K × 75% × 3 = $270K

---

### Sales Targets (Year 1)

| Segment | Count | Avg. ACV | Total Revenue |
|---|---|---|---|
| **Payment Networks** | 2 | $600K | $1.2M |
| **Enterprise Banks** | 4 | $500K | $2.0M |
| **Fintech** | 14 | $80K | $1.1M |
| **Total** | **20** | **$160K avg** | **$4.3M** |

**Notes:**
- Conservative Year 1: Assume only 2 payment networks close (vs. 3-4 possible)
- Fintech target: 14 customers (easier to close, lower ACV)
- Total Year 1 finance revenue: $2M (conservative, $4.3M upside)

---

### Finance Sales Enablement

#### Messaging Framework

**Problem statement:**
"Fraud detection is slow (expensive false positives) or simplistic (misses real fraud). Credit decisions take days (customer friction). Risk scoring is opaque (regulatory risk)."

**Solution statement:**
"CORETEX makes financial decisions at L1 speed: 8.16e9× the decision rate of an LLM routing call (NUMBERS.md). Every decision is auditable. Every rule is deterministic."

**Key talking points:**
1. **Speed:** Real-time decisions (100M+ decisions/day)
2. **Accuracy:** Catches fraud better than neural networks
3. **False positive reduction:** 20-30% fewer declined legitimate transactions
4. **Cost reduction:** Per-transaction pricing scales
5. **Compliance:** 100% audit trail (SOX, AML, fair lending)
6. **Explainability:** Every denial reason shows to customer (improves satisfaction)

---

#### Sales Collateral

1. **One-pager:** Fraud detection use case (1M transactions = $X revenue impact)
2. **ROI calculator:** "Input your transaction volume → see fraud savings"
3. **Technical spec:** API latency, throughput, integration time
4. **Case study template:** (First customer reference)
5. **Compliance document:** Fair lending compliance, audit logging
6. **Integration guide:** API docs, example queries, SDKs (Python, Node.js)

---

### Sales Process Workflow

**Shorter cycle than healthcare (2-3 months vs. 4-6 months)**

**Stage 1: Outbound (Week 1)**
- Email to fraud officer: "We reduce false positives by 20% on fraud detection"
- Goal: 30-min call

**Stage 2: Discovery Call (Week 1-2)**
- Understand current fraud detection system
- Quantify pain point: "What % of transactions are flagged?" "How many false positives?"
- Propose: "Let's test on 1M transactions, 1 week pilot"

**Stage 3: Pilot Setup (Week 2-3)**
- Get historical transaction data (anonymized)
- Load into CORETEX fraud detection kernel
- Compare results: CORETEX vs. current system

**Stage 4: Pilot Results (Week 3-4)**
- "CORETEX caught 98% of fraudulent transactions"
- "Reduced false positives by 25%"
- "At your volume, saves $2M/year"
- Decision: Extend to production or decline?

**Stage 5: Contract (Week 4-5)**
- Legal review (usually 1-2 weeks)
- Standard SaaS agreement + data processing agreement
- Sign: Multi-year contract (3-5 years typical)

**Stage 6: Integration (Week 5-8)**
- API integration (typically 2-4 weeks for fintech)
- Load production decision rules
- Go-live: Start using for real transactions

---

### Sales Targets by Segment

#### Payment Networks (Target: 2-3 by EOY 2026)

**Primary targets:**
- **PayPal** (largest, processes $100B+/year)
- **Square** (faster to move, entrepreneurial)
- **Stripe** (ambitious, wants best technology)

**Approach:**
- Founder/CEO outreach to VP Fraud
- Emphasize: Speed + explainability + cost reduction
- Propose multi-year partnership: "Co-market CORETEX as PayPal's fraud engine"

**Timeline:** Q2-Q3 outreach, Q4 pilot, Q1 2027 production

**Expected Year 1 close:** 2 payment networks × $600K = $1.2M revenue

---

#### Enterprise Banks (Target: 4-6 by EOY 2026)

**Primary targets (US):**
- **JPMorgan Chase** (CFO budget, AML/fair lending priority)
- **Wells Fargo** (rebuilding trust, wants new tech)
- **Goldman Sachs** (risk management budget)
- **US Bank** (mid-market, eager early adopter)

**Approach:**
- VP Sales to VP Risk/Fraud
- Position as: "Regulatory compliance + fraud reduction"
- Lead with fair lending angle (deterministic = no discrimination)

**Timeline:** Q1-Q2 outreach, Q3-Q4 RFP response, Q1 2027 POC start

**Expected Year 1 close:** 2-3 banks × $500K = $1M+ revenue

---

#### Fintech Platforms (Target: 15-20 by EOY 2026)

**Target list (sample):**
- Wise (money transfer, high volume)
- Flutterwave (emerging markets, growing)
- Checkout.com (payments, ambitious)
- Adyen (payments, European)
- Sift (fraud, existing customer base)

**Approach:**
- Outbound email campaign (5-10 targets/month)
- Quick pitch: "Reduce fraud losses by 20%"
- Fast-track pilots (week-long POCs)

**Timeline:** Q2-Q4 continuous outreach, Q4 multiple pilots/closes

**Expected Year 1 close:** 10-15 fintech × $80K = $800K-1.2M revenue

---

### Sales Metrics & Targets

| Metric | Q1 | Q2 | Q3 | Q4 | Total |
|---|---|---|---|---|---|
| **Outbound emails sent** | 0 | 20 | 30 | 40 | 90 |
| **Demos conducted** | 0 | 5 | 8 | 10 | 23 |
| **Pilots started** | 0 | 2 | 4 | 6 | 12 |
| **Deals closed** | 0 | 0 | 1 | 4 | 5 |
| **Revenue generated** | $0 | $0 | $100K | $1.9M | $2M |

---

## Combined Sales Targets (Year 1)

| Segment | Customers | ACV | Revenue | Pipeline |
|---|---|---|---|---|
| **Healthcare** | 5 | $100K | $500K | 25 prospects |
| **Finance** | 20 | $100K | $2M | 90 prospects |
| **Total** | **25** | **$100K avg** | **$2.5M** | **115 prospects** |

**Key metrics:**
- 2-3% close rate (25 closed / 115 pipeline)
- 4-6 month average sales cycle (blended)
- $40K CAC
- 25-year LTV (healthcare stickier than finance)

---

## Sales Team Hiring

### Year 1: 2 Healthcare AEs + 2 Finance AEs

**Healthcare AE (Mayo Clinic focus):**
- Hire: Q1 2026
- Background: Healthcare IT vendor sales (Epic, Veradigm)
- Quota: $500K (1 large customer + 2-3 regional)
- Compensation: $150K base + commission

**Finance AE (Payment network focus):**
- Hire: Q2 2026
- Background: Fintech/fraud prevention sales
- Quota: $1M (mix of payment networks + enterprise banks)
- Compensation: $150K base + commission

**VP Product (oversees both):**
- Hire: Immediate
- Background: Healthcare + Finance SaaS experience
- Responsibility: Territory planning, deal support, customer success

---

### Year 2: Scale to 6-8 AEs

**By Year 2:**
- 3 healthcare AEs (regional focus: West, Midwest, East)
- 3 finance AEs (segment focus: networks, banks, fintech)
- VP Sales hired (dedicated to field operations)
- Sales Development Reps (SDRs) for lead generation
- Customer Success Manager (ongoing customer support)

---

## Success Metrics

| KPI | Target | Owner |
|---|---|---|
| **Year 1 healthcare revenue** | $500K | Healthcare AE |
| **Year 1 finance revenue** | $2M | Finance AE |
| **Total Year 1 ARR** | $2.5M | VP Product/CEO |
| **Customers acquired** | 25 | VP Product |
| **Pilot close rate** | 60% (pilots → production) | Sales team |
| **CAC payback period** | <2 months | VP Product |
| **Net retention rate** | >100% (expansion revenue) | Customer Success |
| **Pipeline velocity** | 115 → 25 closed (22% conversion) | Sales team |

---

## Conclusion

**Year 1 sales strategy is customer-centric, segment-specific, and achievable.**

- Healthcare: Focus on academic medical centers (Mayo, Johns Hopkins, Cleveland Clinic) as reference customers
- Finance: Fast-track fintech pilots (short cycles, quick closes)
- Combined: $2.5M ARR from 25 customers

This foundation positions CORETEX for Year 2 scaling to $50M+ ARR with expanded sales team and proven customer success stories.
