# CORETEX
### Cache-Only Real-Time Execution of Tabular Experts

**A decision layer for AI agents.** It compiles an LLM's yes/no/escalate judgments into integer kernels and lookup tables, so most decisions never reach the LLM.

> - On my agent's live traffic, **64.4% of decisions** are now answered by a compiled table instead of the LLM. The LLM takes **259 ms** per decision; the table answers at **10.7 million per second**.
> - The integer decision itself costs **1.00–1.02×** a plain memory copy on five GPU architectures. **The math is free, and throughput is set by bytes moved.**
> - That is why a 2013 laptop CPU makes **21.29 billion decisions per second**, at 83% of its DDR3 bandwidth.

---

## The Discoveries

Ranked by strength of evidence. Every number comes from a terminal session on real hardware; see [Evidence](#evidence).

### 1. The decision arithmetic is free

Three kernels with **byte-identical memory traffic** were run on each card: read only, read + copy, and read + decide (a 9-operation integer decision, no table, no gather). Turning the copy into a decision costs nothing measurable:

| Card | Read GB/s (% of spec) | Copy % of spec | **Arithmetic cost** (copy → decide) | Output removal gain |
|---|---|---|---|---|
| CMP 170HX | 939 (70%) | 97% | **1.02×** | 1.24× |
| Tesla V100 | 757 (84%) | 83% | **1.01×** | 1.53× |
| RTX 3060 | 333 (92%) | 92% | **1.00×** | 1.50× |
| GTX 1660 Ti | 264 (92%) | 86% | **1.00×** | 1.59× |
| RTX 2080 Ti* | 27 (4%) | 3% | **1.01×** | 1.99× |

\*Faulty card, stuck at 645 MHz.

Every gap decomposes into three terms: the write (1.00–1.31×, cheap), memory efficiency (8–30% short of spec, not fixable in code), and the output (1.24–1.99×). **There is no compute gap to close on any card.**

### 2. Throughput = bandwidth ÷ bytes per decision

Because the math is free, the only lever is bytes per decision, and the overlooked bytes are the **output**.

- **GPU, removing the per-decision output byte:** 1.24–1.99× on all five cards.
- **CPU, halving bytes per decision (2 B → 1 B) doubles throughput:** i5-13420H 16.10 → 32.28 billion/s; i7-4910MQ 10.95 → 21.29 billion/s.
- **The CPUs run at their DRAM limit:** the i7-4910MQ moves 21.29 GB/s of a 25.6 GB/s peak (83%, dual-channel DDR3-1600); the Ryzen 9950X moves 53.27 of 89.6 GB/s (59%).
- **Packing to 4 bits (2 → 1 B/dec) helps most GPUs, but not all:**

  | Card | 2 B/dec | 1 B/dec | Change |
  |---|---|---|---|
  | CMP 170HX | 408.6e9 | 347.5e9 | **0.85×, slower** |
  | Tesla V100 | 254.0e9 | 285.5e9 | 1.12× |
  | RTX 3060 | 109.7e9 | 148.0e9 | 1.35× |
  | RTX 2080 Ti* | 6.8e9 | 10.7e9 | 1.56× |

  If the input read were the only limit, halving it would give ~1.5× everywhere. It doesn't, so packing cost and output traffic matter per card.

### 3. On live agent traffic, 64% of decisions skip the LLM

This is the result that matters for the original goal: running an agent fleet without paying an LLM call for every decision.

| Decision path | Rate |
|---|---|
| LLM decision head, 1 decision | 259 ms |
| LLM decision head, 64 decisions batched | 124.8/s |
| Compiled decision table | **10,695,060/s** |

- **The first table** (143 entries) covered only 10.4% of a cold stream, because it had been fit on a stale 352-row log.
- **Refit on the real 32,337-row log**, it reached a **64.4% online hit rate** on 24,477 live rows with 8,726 distinct keys.
- **Decisions the table doesn't cover** fall through to the LLM.

### 4. Fast on cheap and old silicon

The integer decision kernel (`-O3 -march=native -fopenmp` on CPU, Triton on GPU), verified exact:

**CPU**

| CPU | Year | Decisions/s | Bytes/dec |
|---|---|---|---|
| Ryzen 9950X (AVX-512, 32 threads) | 2024 | **53.27 billion** | 1 (4-bit packed) |
| i5-13420H | 2022 | **32.28 billion** | 1 |
| Xeon E5-2699 v4 | 2016 | **28.55 billion** | 2 |
| i7-4910MQ | 2013 | **21.29 billion** | 1 |

**GPU** (u8 output → count-only)

| GPU | u8 out | Count-only | Tuned count-only |
|---|---|---|---|
| CMP 170HX (mining card) | 423e9 | 524e9 | **697.5e9** |
| Tesla V100 | 247e9 | 376e9 | 376e9 |
| RTX 3060 | 111e9 | 166e9 | 161e9 (best config) |
| GTX 1660 Ti | 83e9 | 132e9 | 129e9 (best config) |
| RTX 2080 Ti* | 7e9 | 14e9 | — |

The tuned column comes from a separate config sweep, so it doesn't line up exactly with the other two.

**Multi-model kernel.** M models evaluated per input row, 2-bit packed verdicts; each model's verdict counts as one decision.

| GPU | M | Verdicts/s | Bytes/verdict | Implied bandwidth |
|---|---|---|---|---|
| Tesla V100 | 128, config (128,2,3) | **991.2e9** | 0.266 | ~264 GB/s of ~900 |
| CMP 170HX | 64 | **682e9** | — | 181.2 GB/s |
| CMP 170HX | 32 | 635.2e9 | — | 178.7 GB/s |

The CMP 170HX is a crippled, mining-only card that sells cheaply used. It hits 697.5 billion decisions/s on the count kernel.

### 5. Bit-exact on every card

- **Every card:** 0 / 65,536 state mismatches against a NumPy reference, flags included.
- **Cross-kernel:** the u8 approve-count equals the count kernel's result on every card.
- **Expert-0 lane (`readonly_recon`) on 100,000 live records:** the LUT path (one gather per row) and the compare kernel produce equal verdict bits. Approve 69.4%, escalate 30.6%, deny 0.0%.

### 6. Grid tuning mattered on exactly one card

On the CMP 170HX, the count kernel went from default `(1024,4,3)` at 401.3e9/s to `(8192,1,1)` at **697.5e9/s, 1.74×**. The mechanism is atomics: 146,000 programs → 18,300 means 8× fewer atomic adds. On the V100 (1.00×), RTX 3060 (1.01×) and GTX 1660 Ti (1.01×), tuning did nothing.

Multi-model on the V100: `(128,1,2)` → `(128,2,3)` gave 940.6 → 991.2e9/s (+5.1%).

### 7. The interface costs far more than the work

Same engine, different doors:

| Interface | Throughput |
|---|---|
| LLM model call | 64/s |
| `POST /v1/decide` (HTTP JSON) | 640/s |
| `POST /v1/decide/batch` | 0.98 M/s |
| `POST /v1/decide/binary` | 504 M/s |
| HTTP resident sessions (historical figure from project notes) | 3,879 M/s |
| In-process kernel (V100 multi-model) | 991.2 billion/s |

A single JSON request spends **~1,560 µs of overhead around ~1 µs of work** (99.94%). The in-process kernel is ~1,966× the binary HTTP path.

---

## Open Question: the CMP 170HX's ~184 GB/s plateau

On the CMP, streaming kernels reach 939–1,227 GB/s of a ~1.33 TB/s bus. The multi-model and 2-bit gather kernels plateau near **184 GB/s**: 181.2 GB/s at M=64, 178.7 at M=32, and 182.5–183.8 on the 2-bit wall test.

Some kernels exceed that plateau (decide_z at 542 GB/s, z-space at 507–521 GB/s). My notes attribute this to L2 residency, but the cause of the plateau hasn't been characterized. It could be the access pattern, a firmware limit on this mining SKU, or something else. Help pinning it down is welcome.

---

## The Design: Lanes, Tables, and the Verdict Word

- **State:** Trust (256) × Risk (256) × Nu (2) × Un (2) = 2¹⁸ = 262,144 cells.
- **One expert lane** at 2 bits per cell = **64 KB**. `00` approve, `01` deny, `10` escalate.
- **The verdict word:** 32 lanes × 2 bits = one u64 (4³² = 2⁶⁴). A joint table mapping every state to its full 32-lane word is 262,144 × 8 B = **2 MB**. That fits in L2/L3 on every part tested, but not in GPU shared memory.
- **Fitting:** each lane is a linear score z = w·x + b fit by IRLS logistic regression, with an escalation band (lo, hi) in u8 z-space. Per-lane Neyman-Pearson / Fisher LDA derivation is the planned refinement; under Gaussian class-conditionals, the linear z is the log-likelihood ratio.
- **Expert-0, `readonly_recon`:** w = (0, −1, 0, 0, 0), b = +2.3, a pure anti-risk projection that escalates on z ∈ [118, 170). Built and verified. **The other 31 lanes follow the same template and are not built yet.**
- **Learning loop:** each lane refits only on outcome receipts from rows it fired on.
- **Wave 1 / Wave 2 tool schema:** the agent LLM first classifies intent into four states (recon / read / write / test), then fills closed arguments for that intent only. The table then gates the call.

---

## Where This Goes

These are next experiments, not results.

- **Build the other 31 lanes** and benchmark the 2 MB joint table end to end on live traffic.
- **AI agent guardrails.** Check every tool call against a fixed, signed, diffable policy in nanoseconds.
- **FPGA build.** One 64 KB lane is 512 Kbit and fits the block RAM of a ~$150 Artix-7 (XC7A35T: 1,800 Kbit). Expect single-cycle lookups at ~400–500 MHz with fixed latency. Feeding inputs fast enough is the expected bottleneck.
- **Line-rate network policy.** The table as an eBPF/XDP map, deciding before the kernel network stack.
- **Mining + decisions on one card.** Run both on the CMP 170HX and measure each alone vs together. Both stream through HBM, so contention is expected; the question is how much.
- **AVX-512 wide verdicts.** 256 lanes × 2 bits in one register. The AND is one instruction; the lookups feeding it are the cost.
- **Side-channel hardening.** Cache timing can reveal which cell was read, which leaks the input state. Plan: L3 partitioning (Intel CAT / AMD L3 QoS), isolated cores with SMT off, and a constant-time variant.

## Design Properties and Limits

- **State, not history.** Each verdict depends only on the current state, so no context window is needed. The table also sees nothing outside that state, so verdict quality depends on how Trust, Risk, Nu and Un are computed upstream. Whoever controls those features controls the verdict.
- **Deterministic is not the same as correct.** The table can't make up an answer, but it can be consistently wrong. Coverage (64.4% today) and accuracy are measured, not assumed.
- **Little headroom in hand-tuned assembly.** Kernels already run at 70–97% of spec bandwidth, so PTX/SASS can't buy much.
- **A router, not a generator.** It answers small, closed decisions. It complements an LLM; it doesn't replace one.

---

## Evidence

Photos of live terminal sessions.

**Gap table: arithmetic 1.00–1.02×, output removal 1.24–1.99×, five cards**
![Gap table](images/gap-table.jpg)

**Arithmetic decision kernel on every card, verified 0/65,536**
![Arithmetic kernel](images/arithmetic-kernel.jpg)

**Packing 2 → 1 B/dec per card**
![Packing](images/packing.jpg)

**Grid tuning: CMP 1.74× from fewer atomics; other cards 1.00–1.01×**
![Grid tuning](images/grid-tuning.jpg)

**Live workload: LLM 259 ms vs compiled table 10.7 M/s**
![Decision path](images/decision-path.jpg)

**One-card gap decomposition (V100)**
![Gap decomposition](images/gap-decomposition.jpg)

**CPU kernels, interfaces, convergent finding**
![CPU benchmarks](images/cpu-benchmarks.png)

**Expert-0 bit-exact verification on 100k live records**
![Expert verification](images/expert-verification.jpg)

**RECONCILIATION.md: bandwidth per kernel on the CMP 170HX**
![Reconciliation](images/reconciliation.jpg)

---

## Related Repositories

| Repo | What it shows |
|---|---|
| [`CMP100-210xFULLTENSORSxGEN3x1`](https://github.com/mintoriakamoto/CMP100-210xFULLTENSORSxGEN3x1) | CMP tensor-core and PCIe Gen3 unlock work |
| [`hercules`](https://github.com/mintoriakamoto/hercules) | LLM serving: 855.6 tok/s prefill, 357.5 tok/s aggregate (8 slots) |
| [`tenselerate`](https://github.com/mintoriakamoto/tenselerate) | llama.cpp fork |
| [`vecpool-sha3-256t-miner`](https://github.com/mintoriakamoto/vecpool-sha3-256t-miner) | SHA3-256T CUDA miner |
| [`Strata`](https://github.com/mintoriakamoto/Strata) | RDNA3 WMMA GEMM, MTP kernel stack |

## License

GPL-2.0

---

*Jonathan Cook · Independent research · 2026*
