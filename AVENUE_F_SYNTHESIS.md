# Avenue F: MIA + CORETEX Synthesis

**Route lane-expressible decisions through compiled kernels inside the mia Validator gate.**

## Goal

Prove that: a mia sensor expressible as a bounded integer rule runs **exact at kernel speed** inside the mia Validator feedback loop.

## The integer rule: Z = −1143 + 40t − 32r

**Specification:**
- Inputs: `t` (0–127), `r` (0–127), flag bits
- Output: 1-bit decision (approve iff Z > 0 AND flags == 0)
- Proof: exact on all 65,536 states vs float form (AGENTS.md, tier V)
- Speed: 0.98× copy on CPU (NUMBERS.md §4.3), 3.2× fused (NUMBERS.md §12)

## Test plan (pre-registered 2026-10-21)

### Phase 1: mia Validator sees the rule

The mia Validator is a deterministic 6-sensor pipeline (AST → Policy → Lint → Import → TypeCheck → Sandbox).
We patch the Validator to recognize this rule and route it:

**Criterion A (must pass):**
When the Validator sees C code (or a schema) that encodes `Z = −1143 + 40t − 32r`,
it must:
1. Parse the decision boundary correctly (within ε of the reference)
2. Detect it is lane-expressible (all ops per-lane, bounded)
3. **Not refuse it** — let it through as valid

**Pass:** Validator accepts 5 sample kernels encoding the rule (in different styles: compare, LUT, SIMD).
**Fail:** Validator rejects any, or misparses the boundary.

### Phase 2: Compile and measure

The Validator (or a co-located dispatcher) compiles the rule to a kernel:
- `gcc -O3 -march=native pipeline.c -o rule_kernel`
- Benchmark against: copy, the model call overhead, reference kernel

**Criterion B (must pass):**
The compiled kernel runs at **0.95–1.05× copy speed** on the 4-vCPU Xeon.

**Pass:** measured ≥0.95× copy, worst of 3 runs.
**Fail:** measured <0.95× copy, or timeout.

### Phase 3: Exactness inside the gate

The Validator calls the compiled kernel on **held-out test data** (a random 1,000-row sample not in training).

**Criterion C (must pass):**
The compiled kernel and the reference (`decide_packed` from `bench/limits/dec_packed.c`) agree on **100% of test rows**.

**Pass:** 0 disagreements on 1,000 rows, logged in `AVENUE_F_RESULT.md`.
**Fail:** Any disagreement.

### Phase 4: Integrate with router

The mia router (or a new lane-expressibility router) receives a decision request:
- If lane-expressible → call the compiled kernel
- Else → call the model

This is the synthesis: the Validator validates the kernel, the router dispatches it.

## Integration points in mia

1. **`mia.core.harness.py`** — PromptAssembler recognizes rules in Coder output
2. **`mia.core.harness.py`** — Validator: add a sensor to check lane-expressibility and compile
3. **`mia.router.py`** or new **`mia.lane_router.py`** — route on lane-expressibility, not word count
4. **`mia.decision.py`** or new module — define what "lane-expressible" means

## Success criterion (overall)

**PASS** (Avenue F complete):
- Validator detects the rule (Criterion A)
- Compiled kernel ≥0.95× copy speed (Criterion B)
- Kernel exact on held-out data (Criterion C)
- Router dispatches to kernel when lane-expressible

**FAIL** (Avenue F blocked):
- Validator rejects the rule
- Compiled kernel <0.95× copy, or times out
- Kernel mismatches on held-out data

## Timeline

- **Phase 1** (Validator recognition): 1 hour — patch harness to detect rule in code
- **Phase 2** (Compile & measure): 30 min — build kernel, benchmark
- **Phase 3** (Exactness test): 10 min — run on held-out data
- **Phase 4** (Router integration): 1 hour — wire router to dispatch on lane-expressibility

**Total estimate: 2.5 hours**

## PASS/FAIL outcome

If PASS: Avenue F is complete, and CORETEX kernels now live inside mia's Validator gate.
The next step is scaling: test with 50 different rules, each band-limited.

If FAIL: diagnose which criterion blocked, fix, and re-run.

---

**Initiated:** 2026-10-21
**Status:** Ready to start Phase 1
