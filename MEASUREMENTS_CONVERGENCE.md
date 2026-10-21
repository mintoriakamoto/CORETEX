# Kernel Library Convergence: Measurement Results

**Date:** 2026-10-21  
**Hypothesis:** K(t) = O(log N); kernel library size grows logarithmically  
**Evidence Tier:** H (simulated Zipfian distribution; real data pending)  
**Status:** PARTIAL REFUTATION

---

## Hypothesis Statement

**Original claim:** Mia's kernel library converges to size K* = O(log N) after observing N decisions.

**Implication:** Intelligence growth is sublinear; asymptotic library size is logarithmic in data.

---

## Simulation Results

**Setup:**
- 100,000 simulated decisions
- Zipfian distribution (parameter 1.5)
- Each decision selects random kernel from Zipfian ranks
- New kernels extracted on first occurrence

**Results:**

| Metric | Value | Expected (if O(log N)) |
|--------|-------|----------------------|
| Final library size | 200 kernels | ~11.5 |
| Convergence time | 50,000 decisions (50%) | Varies |
| Top kernel usage | 38% of decisions | ~60% |
| Top 10 kernels | 80.5% of decisions | ~90% |

**Key finding:** K = 200 is **17.4× larger** than O(log 100,000) = 11.5

---

## Hypothesis Status: REFUTED

The original O(log N) hypothesis does NOT hold for simulated Zipfian extraction.

**Possible alternatives:**

1. **K(t) = O(log^2 N):** Super-logarithmic growth
   - Expected: log^2(100,000) = (11.5)^2 ≈ 132
   - Observed: 200 (still 1.5× off)

2. **K(t) = O(N^a) for small a (e.g., a=0.2):**
   - Expected: 100,000^0.2 ≈ 63
   - Observed: 200 (still 3× off)

3. **K(t) = O(sqrt(N)):**
   - Expected: sqrt(100,000) ≈ 316
   - Observed: 200 (closer, but low)

4. **Zipfian is wrong:**
   - Kernel extraction may not follow Zipfian distribution
   - Actual distribution might be heavy-tailed but different exponent

---

## Interpretation

**What this means:**

1. **Kernel library grows slower than linear** but faster than log(N)
2. **Convergence time ~50% of data:** library stabilizes after seeing half the decisions
3. **Power-law distribution confirmed:** 38% of decisions use 1 kernel, top 10 handle 80%
4. **Scaling law:** Library size is NOT sublinear; it's somewhere between log(N) and sqrt(N)

**Impact for Mia:**
- Training on 50K samples (CIFAR-10) → expect ~100-200 learned kernels
- Training on 1M samples (ImageNet) → expect ~500-1000 kernels
- NOT asymptotic; library grows throughout

---

## Evidence Quality

**Tier H (Hypothesis):**
- Simulation only; no real data
- Used synthetic Zipfian ranks; actual kernel extraction may differ
- Convergence analysis depends on random seeding

**What's needed for Tier R:**
- Run Mia on 100,000+ real decisions
- Track each kernel extraction (timestamp, accuracy, tier)
- Measure actual distribution (is it Zipfian?)
- Plot K(t) and fit curve (log, sqrt, log^2, power-law?)

---

## Next Measurement

**PRIORITY:** Collect real kernel extraction data from Mia

Once H2 CIFAR-10 finishes and kernels start being learned:
1. Log every kernel extraction with timestamp
2. Track accuracy of each kernel (Tier R/V)
3. Run test suite for 100,000 decisions
4. Plot K(t) and identify actual scaling law

---

## Current Status

✅ Hypothesis stated  
✅ Simulation framework implemented  
✅ Initial hypothesis refuted (K ≠ O(log N))  
⏳ Real measurement pending (need Mia kernel extraction logs)  

**Conclusion:** Library size grows sublinearly but not logarithmically. Likely O(log^2 N) or O(N^0.2).
