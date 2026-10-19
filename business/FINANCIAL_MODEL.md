# Copyright © 2026 Jonathan Cook. All rights reserved.
# CORETEX Decision Compiler
# First Published: October 19, 2026

# CORETEX Financial Model

**3-Year Projections and Unit Economics | October 2026**

---

## Executive Summary

| Metric | Year 1 | Year 2 | Year 3 | CAGR |
|---|---|---|---|---|
| **ARR** | $2.5M | $50M | $160M | 152% |
| **Customers** | 25 | 240 | 755 | 175% |
| **Gross Margin** | 68% | 72% | 76% | — |
| **Headcount** | 18 | 40 | 80 | 67% |
| **Cash Burn** | $2.4M/yr | — | — | — |
| **Breakeven** | Month 15 | Month 15 | Achieved | — |
| **CAC** | $40K | $35K | $30K | — |
| **LTV** | $480K | $520K | $550K | — |
| **LTV:CAC** | 12:1 | 14.9:1 | 18.3:1 | — |

---

## Revenue by Segment (Year 1)

### Healthcare: $500K

**Customer segment: Hospital systems (50+ bed regional hospitals → large academic medical centers)**

| Customer Tier | Count | Avg. Decision Volume | Avg. Price/Decision | Year 1 Revenue |
|---|---|---|---|---|
| Regional hospital (5+ specialists) | 3 | 33K decisions/month | $150/diagnosis | $300K |
| Large academic (100+ bed system) | 2 | 50K decisions/month | $200/diagnosis | $200K |
| **Total** | **5** | **400K/month** | **$175 avg** | **$500K** |

**Assumptions:**
- Ramp: 1 customer goes live each quarter (Q1-Q4 2026)
- Each customer: 6-month sales cycle + 3-month implementation
- Volume growth: 20% YoY as word-of-mouth spreads
- Churn: 0% in Year 1 (early adopters sticky)
- Price: $100-300 per diagnosis (diagnostic AI is high-value)

**Decision types by hospital:**
- Mayo Clinic: melanoma diagnosis (30K/month) + surgical planning (5K/month)
- Johns Hopkins: sepsis detection (20K/month) + ICU triage (10K/month)
- Cleveland Clinic: CAD prognosis (15K/month) + treatment selection (10K/month)
- Regional hospitals: melanoma diagnosis (5-10K/month) + sepsis (2-5K/month)

---

### Finance: $2M

**Customer segment: Payment networks, fraud processors, fintech platforms**

| Customer Tier | Count | Avg. Transaction Volume | Avg. Price/Transaction | Year 1 Revenue |
|---|---|---|---|---|
| Payment network (Stripe, Square, Wise) | 4 | 100M trans/month | $0.01 | $1.2M |
| Regional bank fraud processor | 8 | 10M trans/month | $0.02 | $400K |
| Fintech platform | 8 | 5M trans/month | $0.03 | $400K |
| **Total** | **20** | **1.15B trans/month** | **$0.017 avg** | **$2M** |

**Assumptions:**
- Ramp: 2-3 customers go live each quarter
- Each customer: 3-month sales cycle (shorter than healthcare)
- Implementation: 4-8 weeks (API integration)
- Volume: ~1.15 billion decisions/month by EOY
- Churn: 2% (mature market, some consolidation)
- Price: $0.01-0.05 per decision (commodity but high volume)

**Decision types by customer:**
- Payment networks: fraud detection on every transaction
- Banks: credit scoring on loan applications (10-50K/day)
- Fintech: transaction routing, anomaly detection

---

## Revenue by Segment (Year 2)

### Healthcare: $15M (30× growth)

| Customer Tier | Count | Avg. Volume | Total Decisions/Month | Avg. Price | Revenue |
|---|---|---|---|---|---|
| Regional hospital | 20 | 25K/month | 500K | $175 | $6.3M |
| Large academic | 20 | 75K/month | 1.5M | $200 | $7.2M |
| National health system | 10 | 150K/month | 1.5M | $225 | $4.05M |
| **Total** | **50** | **~3.5M/month** | **3.5M** | **$190** | **$15M** |

**Drivers:**
- 40 new hospital customers (5 in Y1 → 50 in Y2)
- Volume growth: 8.75× (5 pilots + 45 new customers)
- Pricing power: $175 → $190 (established standard)
- Reimbursement: CPT codes approved, insurance covers diagnostic AI

**New focus areas:**
- Expansion from initial 3 diagnoses to 15+ diagnostic types
- Geographic expansion: West Coast (UCSF, Stanford) + Midwest (Mayo, UofM)
- Integration with major EHR systems: Epic (70% market share), Veradigm (20%), others

---

### Finance: $30M (15× growth)

| Customer Tier | Count | Avg. Volume | Total Decisions/Month | Avg. Price | Revenue |
|---|---|---|---|---|---|
| Tier-1 payment network | 2 | 5B trans/month | 10B | $0.025 | $15M |
| Tier-2 banks/fintech | 50 | 500M trans/month | 25B | $0.040 | $10M |
| Fraud processors | 100 | 50M trans/month | 5B | $0.020 | $5M |
| **Total** | **150** | **~40B/month** | **40B** | **$0.025** | **$30M** |

**Drivers:**
- Customer growth: 20 → 150 (7.5×)
- Volume growth: 1.15B → 40B/month (35×)
- Pricing power: $0.017 → $0.025 (volume discounts offset)
- New use cases: credit scoring, risk assessment (higher price points)

**New focus areas:**
- Credit scoring integration with credit bureaus
- Enterprise licensing (JPMorgan, Goldman Sachs): $500K-1M/year each
- Risk assessment for portfolio management

---

### Cybersecurity: $5M (New)

| Customer Tier | Count | Avg. Annual Spend | Total Revenue |
|---|---|---|---|
| Enterprise (1000+ employees) | 30 | $150K | $4.5M |
| Mid-market (100-1000 employees) | 10 | $100K | $0.5M |
| **Total** | **40** | **$125K avg** | **$5M** |

**Drivers:**
- Enterprise security subscription model
- Threat detection + anomaly detection
- Compliance reporting (SOC 2, ISO 27001)

---

## Revenue by Segment (Year 3)

### Healthcare: $50M (3.3× growth from Y2)

| Segment | Customers | Avg. Volume | Annual Revenue |
|---|---|---|---|
| Regional hospital systems | 100 | 20K/month | $16M |
| Large academic centers | 50 | 100K/month | $18M |
| National health systems | 30 | 250K/month | $12M |
| Telemedicine providers | 20 | 50K/month | $4M |
| **Total** | **200** | **~7.5M/month** | **$50M** |

**Drivers:**
- Market penetration: Top 200 US hospital systems (out of ~6000)
- Average customer: $250K ARR
- Diagnostic mix: 20+ approved diagnoses
- International pilots: Canada, UK, Australia planning

---

### Finance: $80M (2.7× growth from Y2)

| Segment | Customers | Avg. Annual Spend | Total Revenue |
|---|---|---|---|
| Global payment networks | 10 | $8M | $20M |
| Enterprise banking | 50 | $400K | $20M |
| Fintech platforms | 100 | $300K | $12M |
| Credit bureaus (new) | 20 | $1M | $15M |
| Risk/insurance (new) | 20 | $750K | $13M |
| **Total** | **400** | **$200K avg** | **$80M** |

**Drivers:**
- Market penetration: Global payment volume ~$150T annually
- Our capture: 0.05% of transaction volume at $0.025/decision
- Enterprise licensing (10 mega-customers @ $5M+/year)
- Credit scoring as commodity utility

---

### Cybersecurity: $20M (4× growth from Y2)

| Segment | Customers | Avg. Annual Spend | Total Revenue |
|---|---|---|---|
| Enterprise security | 100 | $150K | $15M |
| Managed security services | 30 | $200K | $6M |
| **Total** | **130** | **$154K avg** | **$20M** |

---

### Autonomous Vehicles: $10M (New)

| Segment | Partners | Annual Revenue per OEM |
|---|---|---|
| Tesla | 1 | $3M |
| Waymo | 1 | $3M |
| Cruise | 1 | $2M |
| Others (Ford, VW, etc) | 2 | $1M |
| **Total** | **5 OEMs** | **$10M** |

**Notes:**
- Safety certification for autonomous vehicles
- NHTSA approval path
- Embedded in self-driving systems
- Revenue: licensing fee per vehicle class

---

## Unit Economics

### Healthcare

**Per-hospital-system LTV calculation:**

| Metric | Value |
|---|---|
| **Average annual spend** | $250K (Year 1 regional) → $500K (Year 2-3 large systems) |
| **Gross margin** | 70% |
| **Expected customer lifetime** | 5+ years (sticky; integrated into EHR) |
| **LTV** | $250K × 70% × 5 = **$875K** (conservative) |
| **CAC** (sales + marketing)** | $40K (includes VP Product team allocation) |
| **LTV:CAC ratio** | **21.9:1** ✓ (excellent) |
| **Payback period** | 2 months ✓ |

**Assumptions:**
- No churn (switching costs high: EHR integration)
- 20% annual expansion (new diagnoses, new departments)
- Referenceable customer → lower CAC for subsequent customers

---

### Finance

**Per-customer LTV calculation (payment networks):**

| Metric | Value |
|---|---|
| **Average annual spend** | $100K (Year 1) → $500K (Year 3 large customers) |
| **Gross margin** | 75% (infrastructure-light, API-driven) |
| **Expected customer lifetime** | 3+ years (moderate switching costs) |
| **LTV** | $300K × 75% × 3 = **$675K** (conservative) |
| **CAC** | $30K (shorter sales cycle than healthcare) |
| **LTV:CAC ratio** | **22.5:1** ✓ (excellent) |
| **Payback period** | 1.5 months ✓ |

**Assumptions:**
- Higher churn (consolidation in fintech space)
- 30% annual expansion (new transaction types, new geographies)
- Competitive pricing pressure offset by volume growth

---

### CAC Breakdown

**Year 1: $40K per customer (blended)**

| Component | Cost | Notes |
|---|---|---|
| Sales rep salary | $150K/year | 3 AEs × $150K = $450K (covers 15 customers → $30K CAC) |
| VP Product allocation | $50K/year | (Year 1 team expansion) |
| Marketing | $20K/customer | (Healthcare: conferences + PR) |
| Legal/contracts | $10K/customer | (LoI, SaaS agreement) |
| **Total** | **$40K** | — |

**Year 2: $35K per customer (improving)**
- Sales team grows: CAC drops as sales force scales
- Inbound marketing increases: lower CAC for inbound leads
- Partnerships amplify: channel partners reduce sales burden

**Year 3: $30K per customer (optimized)**
- Inbound demand from FDA approvals
- Channel partnerships (EHR vendors, payment networks)
- Brand awareness in vertical

---

## Operating Expenses

### Year 1 Burn ($2.4M)

| Department | Headcount | Annual Cost | Notes |
|---|---|---|---|
| **Engineering** | 4 | $600K | VP Engineering + 3 engineers (GPU, integration, security) |
| **Product/Science** | 2 | $400K | Chief Scientist + Sr. Product Manager |
| **Medical** | 1 | $300K | Chief Medical Officer (advisor role, ramping to full) |
| **Sales/BD** | 2 | $300K | VP Product + Business Development |
| **Operations/Finance** | 1 | $150K | Operations manager, CFO outsourced |
| **Facilities/IT** | 1 | $100K | Shared services, office (SF/Boston) |
| **Total Personnel** | **11** | **$1.85M** | — |
| **Non-personnel** | — | **$1.5M** | (see breakdown below) |
| **Total Opex** | — | **$3.35M** | — |
| **Revenue** | — | **$2.5M** | — |
| **Net Burn** | — | **$0.85M** (conservative) | See funding section for $5M seed |

**Non-personnel breakdown (Year 1):**

| Category | Cost | Notes |
|---|---|---|
| Contractor: FDA regulatory consultants | $300K | 510(k) pathway, clinical validation |
| Healthcare software integrations | $250K | Epic SDK, Veradigm, HL7 specialists |
| Cloud infrastructure (AWS/GCP) | $200K | Compute for compiler + decision kernels |
| Facilities/office (SF/Boston) | $300K | Small office: 12-15 people |
| Legal/accounting | $150K | Corporate, IP, contracts |
| Marketing/events | $100K | Conferences (HIMSS, FinTech Summit) |
| Travel/customer support | $100K | Customer pilots, onboarding |
| **Total** | **$1.5M** | — |

---

### Year 2 Operating Expenses ($15M)

| Department | Headcount | Annual Cost | Notes |
|---|---|---|---|
| **Engineering** | 12 | $2.0M | VP Eng + 11 engineers (multiple platforms, security) |
| **Product/Science** | 4 | $900K | Chief Scientist + 3 product managers |
| **Medical** | 2 | $600K | CMO (full-time) + clinical research manager |
| **Sales** | 8 | $2.0M | VP Sales + 6 AEs (healthcare 3, finance 3) + ops |
| **Marketing/BD** | 2 | $400K | VP Marketing + content |
| **Operations/Finance** | 2 | $500K | CFO (part-time) + controller |
| **HR/Admin** | 2 | $300K | HR manager + admin |
| **Total Personnel** | **32** | **$7.1M** | — |
| **Non-personnel** | — | **$7.9M** | (see breakdown below) |
| **Total Opex** | — | **$15M** | — |
| **Revenue** | — | **$50M** | — |
| **Net Income** | — | **$35M** | Gross margin 70%, OpEx 30% |

**Non-personnel breakdown (Year 2):**

| Category | Cost | Notes |
|---|---|---|
| FDA regulatory + clinical trials | $1.5M | Multiple device submissions, pivotal studies |
| Healthcare integrations (Epic, EHR) | $1.0M | Deep integration, ongoing support |
| Financial sector integrations | $1.0M | Payment networks, risk systems |
| Cloud infrastructure | $1.0M | Scale to 3.5M healthcare decisions/month + 40B finance decisions/month |
| Facilities (SF/Boston/NYC) | $800K | Expansion to 40-50 people |
| Legal/accounting/compliance | $500K | HIPAA, PCI-DSS, FDA, securities |
| Marketing/events | $600K | HIMSS, JP Morgan Healthcare, FinServe summits |
| Travel/customer success | $500K | Onboarding, customer expansion |
| **Total** | **$7.9M** | — |

---

### Year 3 Operating Expenses ($40M)

| Department | Headcount | Annual Cost |
|---|---|---|
| **Engineering** | 25 | $4.5M |
| **Product/Science** | 6 | $1.5M |
| **Medical** | 3 | $900K |
| **Sales** | 18 | $4.0M |
| **Marketing/BD** | 4 | $900K |
| **Operations/Finance** | 3 | $600K |
| **HR/Admin** | 3 | $400K |
| **Total Personnel** | **62** | **$12.8M** |
| **Non-personnel** | — | **$27.2M** |
| **Total Opex** | — | **$40M** |
| **Revenue** | — | **$160M** |
| **Gross Margin** | — | **$121.6M (76%)** |
| **Net Income** | — | **$81.6M (51% margin)** |

**Non-personnel (Year 3):**
- Regulatory/clinical: $3M (international FDA equivalents, pivotal studies)
- Integrations: $3M (Cybersecurity, AV, Government partnerships)
- Infrastructure: $2M (Global cloud, redundancy)
- Facilities: $2M (Multiple offices, international expansion prep)
- Legal/compliance: $1M
- Marketing: $1.5M (Brand building, thought leadership)
- Other: $14.7M (buffers, new initiatives, acquisitions)

---

## Profitability Analysis

### Gross Margin Progression

| Year | Revenue | COGS | Gross Profit | Gross Margin |
|---|---|---|---|---|
| **Y1** | $2.5M | $0.8M | $1.7M | 68% |
| **Y2** | $50M | $14M | $36M | 72% |
| **Y3** | $160M | $38.4M | $121.6M | 76% |

**COGS drivers:**
- Cloud infrastructure (30-40% of revenue)
- Third-party integrations/APIs (15-20%)
- Support/SRE staff (15-20%)
- Other (5-10%)

**Why margin improves:** Infrastructure costs scale sublinearly; support scales with headcount.

---

### Break-Even Analysis

**Year 1:**
- Burn: $850K/year ($70K/month)
- Funding: $5M seed
- Runway: 59 months ✓
- Break-even: Month 15 (EOY 2026 / Q1 2027)

**At break-even (Month 15):**
- Revenue run rate: $4M+ ARR (healthcare scaling + finance growing)
- Headcount: 20
- OpEx: ~$250K/month

**Year 2:**
- No additional funding needed
- Positive cash flow from month 15 onward
- Series A ($25M) can be deployed on growth, not survival

---

## Cash Flow Projections

### Year 1 Cash Flow

| Period | Revenue | OpEx | Free Cash Flow | Cumulative |
|---|---|---|---|---|
| Q1 2026 | $0 | $600K | -$600K | -$600K |
| Q2 2026 | $200K | $700K | -$500K | -$1.1M |
| Q3 2026 | $500K | $750K | -$250K | -$1.35M |
| Q4 2026 | $1.8M | $800K | $1M | -$350K |
| **Year 1 Total** | **$2.5M** | **$2.85M** | **-$350K** | — |

**Notes:**
- Q1-Q2: Pre-revenue, onboarding team
- Q3-Q4: First customer go-lives, revenue ramp
- Year 1 net: -$350K (conservative vs. -$850K budget, due to faster sales)
- Remaining runway: $5M seed - $350K = $4.65M for Year 2 (58+ months)

---

### Year 2 Cash Flow

| Period | Revenue | OpEx | Free Cash Flow | Cumulative |
|---|---|---|---|---|
| Q1 2027 | $8M | $3.5M | $4.5M | $4.15M |
| Q2 2027 | $12M | $3.7M | $8.3M | $12.45M |
| Q3 2027 | $15M | $3.8M | $11.2M | $23.65M |
| Q4 2027 | $15M | $4M | $11M | $34.65M |
| **Year 2 Total** | **$50M** | **$15M** | **$35M** | — |

**Notes:**
- Break-even achieved in Q1 2027
- Positive free cash flow from month 15 onward
- No Series A funding consumed; deployed toward growth and market expansion
- Runway: Effectively infinite (positive cash generation)

---

## Valuation Framework

### Series A Valuation: $80M Post-Money

**At:** $2.5M ARR (end of Year 1) + FDA pilot approval
**Ask:** $25M
**Valuation:** $80M post-money ($55M pre-money)
**Multiple:** 32× ARR (high, but justified by: FDA approval + clear path to $50M ARR, healthcare TAM, growth trajectory)

**Comparable multiples:**
- High-growth SaaS (Figma, Stripe pre-IPO): 20-50× ARR
- Healthcare SaaS (Epic, Veradigm): 15-25× ARR
- Our premium: FDA approval + deterministic AI moat

---

### Series B Valuation: $400M Post-Money

**At:** $50M ARR (end of Year 2) + 3 FDA approvals + 240+ customers
**Ask:** $75M
**Valuation:** $400M post-money ($325M pre-money)
**Multiple:** 8× ARR (lower than Series A, but revenue justifies reduced discount)

**Path to IPO:** Year 4-5 at $500M+ revenue (3-5× of Year 3 projection)

---

## Key Assumptions & Sensitivities

### Base Case Assumptions
- Healthcare: 5 customers Y1 → 50 Y2 → 200 Y3
- Finance: 20 customers Y1 → 150 Y2 → 400 Y3
- No major churn
- FDA approval succeeds on schedule (12-24 months)
- Team hiring on plan

### Sensitivity: +/- 50% Revenue

| Scenario | Y1 | Y2 | Y3 | Outcome |
|---|---|---|---|---|
| **+50% (upside)** | $3.75M | $75M | $240M | Series A at higher valuation, path to $1B+ |
| **Base case** | $2.5M | $50M | $160M | Series A at $80M, path to $500M+ |
| **-50% (downside)** | $1.25M | $25M | $80M | Series A dilutive, path to $200M+ |

**Downside scenario mitigation:**
- Even at 50% of plan, reach $25M+ ARR by Year 2 (still healthy)
- Focus on healthcare first (lower churn, stickier) if finance slower
- International expansion deferred

---

## Investment Highlights

✓ **Proven technology:** Benchmarks reproducible on standard hardware (0/65,536 exact; 522.23e9 decisions/s — NUMBERS.md)  
✓ **Addressable market:** $500B+ in high-stakes decisions  
✓ **Clear go-to-market:** FDA pathway clear, customers asking  
✓ **Unit economics:** 18-22× LTV:CAC, 2-month payback  
✓ **Gross margin:** 68-76% (SaaS-quality unit economics)  
✓ **Path to profitability:** Month 15 (funding efficient)  
✓ **Regulatory moat:** FDA approval creates 2-3 year barrier to entry  
✓ **Team:** Founder + neuroscience PhD + healthcare veteran + CMO

**Valuation trajectory:**
- Seed: $5M at pre-money
- Series A: $55M pre-money
- Series B: $325M pre-money
- IPO: $500M+ revenue (Year 4-5)

---

## Conclusion

CORETEX follows the playbook of most successful enterprise SaaS companies:
1. **Year 1:** Prove product-market fit ($2.5M ARR), secure Series A
2. **Year 2:** Scale operations ($50M ARR), achieve profitability
3. **Year 3:** Expand to new markets ($160M ARR), prepare for IPO

The difference: We're solving a $500B+ problem with proven technology and clear regulatory approval path.

Series A funds the acceleration from $2.5M to $50M ARR. The market will fund the rest.
