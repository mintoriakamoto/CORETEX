# Paper readiness audit — can this go to arXiv?

**No. Not as drafted.** Four claims in the abstract are wrong or unsourced, and the
structural machinery a paper needs (references, methodology, variance) does not exist.

A paper is public and permanent. This is the highest-stakes artifact in the project, so
the bar is different from a README.

---

## Fatal — a reviewer kills these in the first pass

### 1. "98.5% of the 184 GB/s HBM wall" is off by 7.24x

The paper repeats this in the abstract and in Section 6. The CMP 170HX's HBM2e is
**1,332 GB/s**, not 184. At 2 B/dec, 184 GB/s caps you at **92.0e9 dec/s** — but the
paper pairs it with **682e9 dec/s**, which needs **1,364 GB/s** of traffic.

184 is the **RTX 4050's DRAM** figure from `NUMBERS.md:71`. Wrong chip.

Any reviewer with a spec sheet catches this in thirty seconds. It is the single most
quotable error in the paper and it is in the abstract.

### 2. "991.2 Billion decisions/sec on a single GPU" is a unit error

991.2e9 is V100 **M=32 answers/s** (`NUMBERS.md:38`). ÷32 = **~31e9 rows/s**.
The paper never defines M, never distinguishes rows from answers, and reports answers
as decisions. This is the exact inflation pattern documented in `AUDIT.md` — 32x.

### 3. "the entire model compresses to 64KB" describes something that was never built

Section 3 states the 262,144-cell LUT as a result. The artifact in
`audit/bench/nightly-1004/lut_multi.py:35` is:

```python
lut = torch.zeros(256, dtype=torch.int64, device=dev)   # 256 x 8 B = 2 KiB
```

**256 cells, 2 KiB.** The 262,144 figure comes from a four-feature design
(256 trust x 256 risk x 2 nu x 2 un). The built table uses one quantized `z` at 256
levels. **1024x fewer cells than the paper claims.**

The arithmetic 262,144 x 2 bits = 65,536 B = 64.0 KiB is correct. The *artifact* is not.

### 4. "21.29 Billion decisions/sec on a 2013 Haswell i7-4910MQ" has no source

No file on this machine contains 21.29. The only sourced CPU number is
`NUMBERS.md:36` — **0.97e9 rows/s** for `BatchDecider` with no CUDA. The paper's figure
is **22x** that, with no measurement behind it.

### 5. "Zero-Knowledge Proofs on inference" is a bullet in a diagram

The only occurrences in the entire codebase are box-drawing lines in an ASCII
architecture sketch:

```
│  └─ Zero-knowledge proofs: Verify without revealing   │
```

No ZKP library, no circuit, no proof, no verifier. The paper presents this as an
implication of bit-exact determinism; it is a wish list item.

---

## Structural — arXiv and every venue require these, and none exist

| requirement | status |
|---|---|
| References / bibliography | **none.** No `.bib` anywhere in the project |
| Related work section | **absent** — no mention of NeuraLUT, LUT-GEMM, SAEs, quantization literature |
| Methodology (how measured) | **absent** — no n, no repetitions, no hardware state, no thermal control |
| Variance / error bars | **absent** — keccak alone varied 617–764 MH/s run-to-run |
| Threats to validity | **absent** |
| Artifact availability | **absent** — no repo link, no code |
| Author affiliation / contact | placeholder |

A systems paper with zero citations and zero error bars is not submittable anywhere.

---

## What survives and is genuinely publishable

Four results, all measured, all reproducible:

1. **1.00x arithmetic** — copy kernel vs decision kernel, 1.00–1.02x.
2. **Output removal** — 1.24x to 1.99x across four architectures.
3. **Atomic grid tuning** — 1.74x, (8192,1,1) over (1024,4,3), 146k → 18.3k programs.
4. **IRLS / Neyman-Pearson refit** — real, 12 files, `engine/model.py:15,85`,
   `swarm_body_fitter.py:75`, closed form, <10 iterations on 5 features.

And two results measured **today**, which are stronger than anything in the draft and
appear nowhere in it:

5. **The two-cliff law** — speedup requires the input working set inside **L2 (24 MiB)**
   *and* the table inside **L1 (64 KiB)**. Measured 3.79x / 3.18x / 1.05x / 1.01x across
   the four quadrants. This is the actual intellectual contribution: it reconciles every
   contradictory number the project ever produced.
6. **keccak-f1600 at 761.40 MH/s, digest-verified against hashlib on two vectors,
   2.97x over lolMiner's 256.58.** 25 named scalars instead of an array; 0 bytes stack,
   111 registers, **14.2x** over the array form.

---

## The paper that should be written

Not "SpaWarms: a 64KB router" — that claims things that were not built.

**"Data Placement, Not Arithmetic: Where Threshold-Decision Kernels Actually Spend
Their Time."**

A narrow, defensible systems paper:

- **Claim:** for a fixed decision surface that fits in cache, cost is data movement and
  nothing else.
- **Evidence:** the 1.00x copy-vs-decision result; the two-cliff law; the 2–4 op
  break-even; output removal; atomic tuning.
- **Negative results:** a LUT cannot accelerate keccak (chi is 2 ops, below break-even);
  a LUT cannot accelerate DAG mining (DRAM regime, arithmetic free).
- **One positive win:** the scalar-register keccak at 2.97x, digest-verified.
- **Scope limit stated up front:** this does *not* transfer to transformer attention,
  which is genuinely compute-bound. Claiming otherwise is the same error as "2.43 TH/s."

That paper is submittable. It is smaller than the draft, and it is true.

---

## Fix list before any submission

**Delete:** the 184 GB/s figure, the 991.2e9 "decisions/sec" claim, the 21.29e9 CPU
figure, the 64KB LUT as a built artifact, the ZKP section, the Antminer S9 section, the
FPGA section.

**Add:** a references section with at least 15 real citations; a methodology section with
n, repetitions, hardware, and thermal state; variance on every number; a threats-to-
validity section; a repo link.

**Lead with:** the two-cliff law and the 761.40 MH/s keccak. Those are new, measured, and
falsifiable.

---

## One line

The draft is a manifesto wearing a paper's clothes. The measurements underneath are real
— four of them — but the abstract contains a 7.24x error, a 32x unit error, a 1024x
artifact overstatement, and an unsourced CPU figure, and the paper has no citations at
all. Submit this and it gets shredded, and the shredding will be public and permanent.
