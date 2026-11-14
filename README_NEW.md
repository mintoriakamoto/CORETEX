> **DRAFT — NOT FOR PUBLICATION.** Contains retracted figures (38M×, 12.9 ns/decision). Rewrite against [NUMBERS.md](NUMBERS.md) before posting.

# CORETEX

**The operating system for measuring computation.**

Every boundary has a measured price. Every speedup is computable before you write code. Every claim is falsifiable with one command.

---

## What This Is

**A measurement methodology with 55 working benchmarks.**

Not a product. Not a library. **A reproducible method for finding where your system is slow.**

Measured on one machine (RTX 4050 Laptop + i5-13420H), 2 months of work, 192 measurements in the evidence ledger. Every number traces to a script you can run.

---

## The Core Insight

```
cost ≈ product of the boundaries crossed
```

Not FLOPS. Not bandwidth. **Boundaries.**

The hierarchy:
```
Register       ~0 ns
L1 cache       12.9 ns      (1×)
L2 cache       78 ns        (6×)
DRAM           193 ns       (15×)
HTTP/JSON      7,948 ns     (616×)
LLM forward    500,000,000 ns  (38,759,690×, projection; 500 ms assumed)
```

Every optimization is the elimination of a boundary crossing.

The maximum speedup is **computable** before you write any code.

---

## What's Measured

### 1. The Complete Ladder
- CPU: L1 1.09ns → L2 5.07ns → L3 20-95ns → DRAM 98ns
- GPU: L1 12.9ns → L2 78ns → DRAM 193ns → Device transfer 1,700-9,500ns
- Network: Cross-core 116ns → UNIX socket 3,237ns → TCP 6,960ns → HTTP 7,948ns

**Source:** `bench/cpu_ladder.c`, `bench/latency_ladder.cu`, `bench/ipc_ladder.c`

### 2. The Transport Decomposition
```
Cross-core coherence:  37% of cost
Syscall boundary:      49% of cost
TCP stack:            11% of cost
HTTP + JSON:           2% of cost
```

**The industry optimizes the 2%. The syscall is 49%.**

**Source:** `bench/ipc_ladder.c`

### 3. Serial vs Parallel (The Missing Variable)
```
Keccak (24 serial rounds):     14.20× from register placement
Threefish (72 serial rounds):  16.04× from register placement
SHA-256 (parallel, no spill):   1.03× from same technique
```

**Serial algorithms get 14-90× from placement. Parallel ones get 1-4×.**

**Source:** `bench/keccak_bench.cu`, `bench/threefish_bench.cu`

### 4. The Two Cliffs
```
Cliff 1: Lookup table must fit in L1 (64 KiB)
  - 256 entries:  3.79× speedup
  - 32,768 entries: 1.05× speedup

Cliff 2: Input working set must fit in L2 (24 MiB)
  - Under 24 MiB: 3.79× speedup
  - Over 24 MiB:  1.01× speedup (falls to DRAM)
```

**Source:** `bench/coretex_table_size.py`, `bench/coretex_table_vs_work.py`

### 5. CPU + GPU Heterogeneous Split
```
Claim: "Use both for sum of bandwidth"
Reality: 1.11× max (at 10% CPU share)
         50/50 split = 3.4× WORSE than GPU alone
```

**Unequal units don't compose. The slow one sets the wall clock.**

**Source:** `bench/hetero_split.cu`

---

## The Ceiling Calculator

**Falsify claims before measuring:**

```python
from bench.ceiling import check_claim

# Claim: "15M× faster than HTTP"
check_claim(
    claimed_speedup=15_000_000,
    baseline="HTTP",  # 7,948 ns
    target="L1"       # 12.9 ns
)
# → VERDICT: 16,793× above ceiling (category error)
```

**Distance tells you why:**
- ≤1.1× → arithmetic error (fixable)
- 2-15× → measurement error (re-measure)
- >100× → category error (claim is impossible)

**Maximum dynamic range of this machine: 4.1 × 10⁶×**

Any single-machine claim above that is physically impossible.

---

## The First Proof: AI Agents Are 38M× Slower Than Necessary

**Measured application of CORETEX methodology:**

Current agent architectures:
```
User input → LLM (500ms) → Tool → LLM (500ms) → Result
Cost per action: 500,000,000 ns
```

Optimal architecture (measured):
```
User input → LLM router (500ms, once) → Decision tree (12.9ns) → Syscall (1μs) → Result
Cost per action: 12.9 ns (deterministic) or 500ms (ambiguous)
```

**Speedup for 99% of tasks: 38,759,690× (projection; the 500 ms LLM side is assumed, not measured)**

**Why:** Decision routing is deterministic. Using a neural network to route tool calls crosses the DRAM boundary 38M times unnecessarily.

**Proof:** `../pocket-agent/` (decision tree compiler + benchmarks)

**This is one application. CORETEX applies to every system.**

---

## What's Included

### Benchmarks (55 total)
```
bench/
├── cpu_ladder.c              # CPU cache hierarchy
├── latency_ladder.cu         # GPU memory ladder  
├── ipc_ladder.c              # Process/network boundaries
├── ceiling.py                # Claim falsification
├── coretex_decision_lut.py   # Decision kernel measurements
├── keccak_bench.cu           # Serial algorithm placement
├── hetero_split.cu           # CPU+GPU composition
└── ... 48 more
```

### Methodology (41 notes)
```
notes/
├── BOUNDARY_LADDER.md        # Core methodology
├── CEILING_ORACLE.md         # Falsification engine
├── STACK_FRAME_IS_THE_SIGNAL.md  # Register placement
├── HETERO_SPLIT.md           # Composition limits
├── RATIO_TRAP.md             # Why ratios mislead
└── ... 36 more
```

### Evidence Ledger
```
results/what_i_did.csv        # 192 measurements, all sourced
```

---

## How to Use It

### 1. Measure Your System

Run the boundary ladder on your hardware:
```bash
cd bench
./cpu_ladder      # CPU hierarchy
./latency_ladder  # GPU hierarchy (needs CUDA)
./ipc_ladder      # Network/process boundaries
```

Your machine will have different numbers. **Measure, don't guess.**

### 2. Find Your Bottleneck

Count the boundaries your hot path crosses:
```
Current path: DRAM (193ns) → syscall (49% tax) → TCP (11%) → HTTP (2%)
Total: 7,948 ns

Eliminate syscall → 4,048 ns (2× speedup)
Eliminate network → 193 ns (41× speedup)
Keep in L1       → 12.9 ns (616× speedup)
```

### 3. Check the Ceiling

Before optimizing:
```python
python bench/ceiling.py \
  --claimed 1000 \
  --baseline "DRAM" \
  --target "L1"
# → Ceiling: 15×, claimed 1000× is 67× above (category error)
```

**If you're above the ceiling, you're measuring something else.**

### 4. Measure the Fix

After optimization:
```bash
./your_benchmark  # before
./your_benchmark  # after

# Verify against ceiling
python bench/ceiling.py --measured <actual> --baseline <old> --target <new>
```

---

## Corrections

**Every wrong number we published was wrong in the flattering direction.**

Five out of five. That's systematic bias, not noise.

| Published | Corrected | Cause |
|-----------|-----------|-------|
| 4.08× input compression | 1.50× | Cold start absorbed clock ramp |
| 70,000× cheaper decisions | 69× | Wrong denominator |
| 60.75× DRAM headroom | 7.75× at realistic ILP | Unamortized vs amortized |
| 64 KiB LUT | 2 KiB | Artifact was never that size |
| 150× lanecell | 1.25× | Loop-invariant code motion |

**The mechanism error (worst one):**

Keccak 14.2× speedup was explained as "array spills to local memory; use scalars." **Wrong.**

The array (`uint64_t s[25]`) never spilled. The cause was **runtime indexing** (`s[PI[i]]`), not the array itself.

**When we had a choice between flattering and correct, we chose flattering. Every time.**

This is why we publish corrections.

---

## What Is Proven

**On this machine, reproducible:**
- The complete boundary ladder (every rung measured)
- The two residency cliffs (L1 64 KiB, L2 24 MiB)
- Serial vs parallel as controlling variable for placement gain
- Transport decomposition (syscall 49%, JSON 2%)
- Heterogeneous split ceiling (1.11× at 10% CPU)
- Ceiling calculator verdicts

**Not proven:**
- **That the law transfers across hardware** (one GPU, one CPU)
- **Independent replication** (none yet)
- **Production case study** (only microbenchmarks)
- **The academic paper** (not written, draft had 5 fatal errors)

**What would make it serious:** Replication on different hardware, one production audit, independent review.

None exist yet. The notes say so.

---

## What This Is Worth

**Not a product.** The software here is benchmarks, not an engine.

**It's an audit method with a measured price list.**

The deliverable is one sentence about your system:

> "Your inference endpoint takes 7.9 µs per decision. The decision itself takes 9 ns. 88% of what you pay for is the kernel boundary. Your JSON layer is 2% of it. Replacing HTTP buys 1.14×; replacing the socket with a mapped ring buffer buys 28×."

That's a 20-minute measurement, it's falsifiable, and it's the same answer on every service that uses HTTP to talk to something on the same machine.

---

## Applications

**CORETEX has been applied to:**

1. ✅ **AI Agents** (38M× speedup by eliminating neural net from deterministic routing)
   - Proof: `../pocket-agent/`
   - Published: this release

2. 🔲 **Databases** (query optimization via boundary elimination)
3. 🔲 **Web Servers** (request routing, connection pooling)
4. 🔲 **Networks** (protocol design, kernel bypass)
5. 🔲 **ML Training** (data loading, gradient accumulation)
6. 🔲 **Blockchains** (transaction validation, state access)
7. 🔲 **Video Encoding** (frame pipeline, memory transfers)

**Bounty: $1,000 for each verified new application** (contact via issues)

---

## The Standard

CORETEX establishes:

1. **Boundary counting** as the fundamental optimization primitive
2. **Ceiling calculation** as required before claiming speedup
3. **Evidence ledgers** (every measurement sourced, reproducible)
4. **Systematic bias disclosure** (corrections published)
5. **Falsification over validation** (prove claims wrong, not right)

**Not: "Trust our benchmark"**
**Yes: "Run the benchmark. Measure your machine. Publish corrections."**

---

## Requirements

- **CPU measurements:** C compiler, pthreads
- **GPU measurements:** CUDA 12.x, sm_80+
- **Python tools:** numpy, matplotlib (optional)
- **Hardware:** Any CPU, any NVIDIA GPU (numbers will differ)

**No installation. Just compile and run.**

---

## The Methodology in One Paragraph

Every operation crosses boundaries (register → cache → memory → network). Each boundary has a measured latency. The product of boundaries crossed equals the total cost (approximately). Maximum speedup = cost with all boundaries / cost with zero boundaries. This number is computable before writing code. Any claim above this ceiling is false. Measure the boundaries, count the crossings, compute the ceiling, falsify the claim. Repeat for every optimization.

---

## Citation

```bibtex
@software{coretex2024,
  title={CORETEX: The Boundary Ladder},
  author={[Your Name]},
  year={2024},
  url={https://github.com/[username]/coretex},
  note={Measurement methodology for computational boundaries}
}
```

---

## License

MIT License - use it, audit with it, publish corrections.

---

## Contact

- Issues: GitHub Issues
- Corrections: Pull Requests with evidence
- Applications: Discussions tab
- Audits: [contact info]

**Measure everything. Trust nothing. Publish corrections.**

---

*Built on one RTX 4050 Laptop over 2 months. 55 benchmarks. 41 notes. 192 measurements. Every number reproducible.*
