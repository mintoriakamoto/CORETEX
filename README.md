# CORETEX
### Cache-Only Real-Time Execution of Tabular Experts

**A decision layer for AI agents.** It compiles an LLM's yes/no/escalate judgments into integer kernels and lookup tables, so most decisions never reach the LLM.

> - On my agent's live traffic, **64.4% of decisions** are now answered by a compiled table instead of the LLM. The LLM takes **259 ms** per decision; the table answers at **10.7 million per second**.
> - The integer decision itself costs **1.00–1.02×** a plain memory copy on five GPU architectures. **The math is free, and throughput is set by bytes moved.**
> - That is why a 2013 laptop CPU makes **21.29 billion decisions per second**, at 83% of its DDR3 bandwidth.
> - Both GPU records ran on **used crypto-mining cards**: 991.2 billion/s on a CMP 100-210, 697.5 billion/s on a CMP 170HX.

---

## The Principle

**Making a decision is nearly free. Almost all the cost is getting the question to where the answer is.**

The same three-way decision, measured at every layer of this system:

| Where the decision runs | Cost per decision | What you pay for |
|---|---|---|
| Batched GPU kernel | ~0.001 ns (991e9/s) | Bytes streaming through memory |
| In-process, one thread | 6.2 ns | Almost nothing |
| Shared-memory ring, across cores | 116 ns | One cache line moving between cores |
| Minimal HTTP + JSON | 7.9 µs | Kernel crossings (86%) |
| Production endpoint | ~1,560 µs | The server framework (~99.5%) |
| LLM decision head | 259 ms | Running a model |

Eleven orders of magnitude separate the same answer. Each discovery below measures one of those layers. The design rule that follows:

1. Compile judgment into its smallest form: a formula if possible, a table if not, the model only if neither works.
2. Run it in the caller's process.
3. Batch only when a batch already exists.
4. Escalate only what's genuinely new.

---

## The Discoveries

Ranked by strength of evidence. Every number comes from a terminal session on real hardware; see [Evidence](#evidence).

### 1. The decision arithmetic is free

Three kernels with **byte-identical memory traffic** were run on each card: read only, read + copy, and read + decide (a 9-operation integer decision, no table, no gather). Turning the copy into a decision costs nothing measurable:

| Card | Read GB/s (% of spec) | Copy % of spec | **Arithmetic cost** (copy → decide) | Output removal gain |
|---|---|---|---|---|
| CMP 170HX | 939 (70%) | 97% | **1.02×** | 1.24× |
| CMP 100-210† | 757 (91%) | 90% | **1.01×** | 1.53× |
| RTX 3060 | 333 (92%) | 92% | **1.00×** | 1.50× |
| GTX 1660 Ti | 264 (92%) | 86% | **1.00×** | 1.59× |
| RTX 2080 Ti* | 27 (4%) | 3% | **1.01×** | 1.99× |

\*Faulty card, stuck at 645 MHz.

†**CMP 100-210:** a GV100 mining card. Both of mine are flashed with a Tesla V100 VBIOS and tensor-unlocked; see [`CMP100-210xFULLTENSORSxGEN3x1`](https://github.com/mintoriakamoto/CMP100-210xFULLTENSORSxGEN3x1), which credits the CmpUnlocker work by Brazzo978 and duggasco. It identifies itself as a Tesla V100, and its HBM runs at 810 MHz, so its percentages here use ~829 GB/s peak, not the V100's 900. On the CMP 170HX, percentages use 1.33 TB/s, but the tuned count kernel implies 697.5e9 × 2 B ≈ 1,395 GB/s, so the true peak is higher and the CMP 170HX percentages are likely overstated.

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
  | CMP 100-210† | 254.0e9 | 285.5e9 | 1.12× |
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
- **64.4% is the ceiling for an exact-match table.** An online lookup must miss the first sighting of each key, so its maximum hit rate is 1 − 8,726 / 24,477 = **64.35%**. The table already catches every repeat. Going higher means answering states never seen before, which is the job of the analytic 262,144-cell table.
- **Cost:** the batched LLM's marginal cost is (513 − 259) / 63 ≈ 4 ms per extra decision. The table is ~86,000× the batched LLM rate.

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
| CMP 100-210† | 247e9 | 376e9 | 376e9 |
| RTX 3060 | 111e9 | 166e9 | 161e9 (best config) |
| GTX 1660 Ti | 83e9 | 132e9 | 129e9 (best config) |
| RTX 2080 Ti* | 7e9 | 14e9 | — |

The tuned column comes from a separate config sweep, so it doesn't line up exactly with the other two.

**Multi-model kernel.** M models evaluated per input row, with 2-bit packed verdicts. The 0.266 B/verdict figure implies each model's verdict is counted as one decision (~34 B per row at M=128); confirm against the kernel source before quoting.

| GPU | M | Verdicts/s | Bytes/verdict | Implied bandwidth |
|---|---|---|---|---|
| CMP 100-210† | 128, config (128,2,3) | **991.2e9** | 0.266 | ~264 GB/s of ~829 (32%) |
| CMP 170HX | 64 | **682e9** | — | 181.2 GB/s |
| CMP 170HX | 32 | 635.2e9 | — | 178.7 GB/s |

**The multi-model kernel is probably not memory-bound.** Its verdict rate stays roughly flat as bytes per verdict fall (M=16: 703e9 at 0.312 B; M=32: 635e9 at 0.281 B; M=64: 682e9 at 0.266 B). Dividing estimated integer throughput by the verdict rate gives ~7–9 integer ops per verdict on both cards. That points to an instruction-issue ceiling, so the "arithmetic is free" result applies to the single decision kernel, not to this one. This is an inference from the numbers, not yet profiled.

The CMP 170HX is a crippled, mining-only card that sells cheaply used. It hits 697.5 billion decisions/s on the count kernel.

These GPU figures are for inputs already resident on the card. The CMP 100-210's link is PCIe Gen3 x1 (~0.8 GB/s measured), so anything streamed from the host tops out near 0.8 billion decisions/s at 1 B/dec.

### 5. Bit-exact on every card

- **Every card:** 0 / 65,536 state mismatches against a NumPy reference, flags included.
- **Cross-kernel:** the u8 approve-count equals the count kernel's result on every card.
- **Expert-0 lane (`readonly_recon`) on 100,000 live records:** the LUT path (one gather per row) and the compare kernel produce equal verdict bits. Approve 69.4%, escalate 30.6%, deny 0.0%.

### 6. Grid tuning mattered on exactly one card

On the CMP 170HX, the count kernel went from default `(1024,4,3)` at 401.3e9/s to `(8192,1,1)` at **697.5e9/s, 1.74×**. The mechanism is atomics: 146,000 programs → 18,300 means 8× fewer atomic adds. On the CMP 100-210 (1.00×), RTX 3060 (1.01×) and GTX 1660 Ti (1.01×), tuning did nothing.

Multi-model on the CMP 100-210: `(128,1,2)` → `(128,2,3)` gave 940.6 → 991.2e9/s (+5.1%).

### 7. The interface costs far more than the work

Same engine, different doors:

| Interface | Throughput |
|---|---|
| LLM model call | 64/s |
| `POST /v1/decide` (HTTP JSON) | 640/s |
| `POST /v1/decide/batch` | 0.98 M/s |
| `POST /v1/decide/binary` | 504 M/s |
| HTTP resident sessions (historical figure from project notes) | 3,879 M/s |
| In-process kernel (CMP 100-210 multi-model) | 991.2 billion/s |

A single JSON request spends **~1,560 µs of overhead around ~1 µs of work** (99.94%). Note that 640/s is one request at a time (1 / 1,560 µs ≈ 641/s), while the batch and binary rows are batched, so the ladder mixes latency-bound and throughput-bound numbers. The in-process kernel is ~1,966× the binary HTTP path.

---

### 8. On a GPU mining workload, one table read replaces 64 compares

In the Karlsen (KLS, kHeavyHash) work, the multi-lane difficulty gate `decide_multi_lut` replaces 64 threshold compares with **one u64 gather from a 2 KiB table in L1: 3.82× faster** than the arithmetic path, and bit-exact against it.

| Component | Status |
|---|---|
| Triton kernel `kls_triton_lut.py` | Live and tested: 37.9e9 checks/s at M=4, **2,433e9 checks/s at M=32** (n = 2.1M) |
| C/WMMA kernel `heavyhash_mma.cu` | Compiles clean for sm_89 with 0 register spills. FP16 16×16×16 block-diagonal MMA evaluates 4 nonces × 8×8 epoch matrix per `mma_sync`. Epoch matrix, Keccak round constants and LUT fit the 64 KB shared-memory budget |
| Mining | Not yet wired to a pool (needs the stratum `submit_mining_job() → mine()` loop) |

- **What a "check" counts:** a check is one lane-threshold decision, not a kHeavyHash evaluation. These figures are not hashrate.
- **Hashrate needs a direct test:** run the finished kernel against lolMiner's KLS hashrate on the same card.
- **Independent confirmation:** this agrees with the CPU lane crossover in [All 32 Lanes](#all-32-lanes), where the 2 MB table is 4.75× faster than computing 32 lanes. Two machines and two implementations give the same result: many lanes means one table read wins.
- **A design point:** when lanes share one projection z, a 256-entry table indexed by quantized z (256 × 8 B = 2 KiB) holds every lane's verdict and fits in L1. The 2 MB joint table is only needed when each lane has its own projection, as Expert-0 does.

![KLS kernel](images/kls-kernel.jpg)

## Reproduce It

[`bench/coretex_bench.c`](bench/coretex_bench.c) is a standalone C/OpenMP benchmark of the core experiment. It's a clean reimplementation, not the original kerv source. It runs read, copy, decide and count kernels with byte-identical traffic, plus 2-bit and byte-per-state lookup tables, and checks all 65,536 states.

```sh
gcc -O3 -march=native -fopenmp bench/coretex_bench.c -o coretex_bench
./coretex_bench 28 7      # 2^28 rows, best of 7
```

Results on a 4-vCPU cloud Xeon @ 2.8 GHz (AVX-512, 33 MB L3), 0 / 65,536 mismatches:

| Threads | Read GB/s | Decide decisions/s | Arithmetic cost (copy → decide) | Output removal | Byte table ÷ arithmetic | 2-bit table ÷ arithmetic |
|---|---|---|---|---|---|---|
| 1 | 6.6 | 2.69e9 | 1.24× | 1.22× | 2.11× slower | 3.14× slower |
| 2 | 13.0 | 5.29e9 | 1.22× | 1.24× | 2.12× slower | 3.08× slower |
| 4 | 24.0 | 8.55e9 | 1.18× | 1.34× | 2.35× slower | 3.27× slower |

Two findings came out of this run:

- **The arithmetic is free only when memory is the bottleneck.** Here read bandwidth grows linearly with threads, so the cores are the limit, not DRAM, and the decision costs 1.18–1.24×. On the fleet machines, the kernels saturate DRAM and the cost drops to 1.00–1.02×.
- **For a single linear policy, computing beats looking up.** The 64 KB byte table is 2.1–2.4× slower than the 9-operation arithmetic, and the 2-bit table 3.1–3.3× slower, at every thread count, because the gathers don't vectorize like the arithmetic does. With many lanes this flips; see [All 32 Lanes](#all-32-lanes).

---

### Frontier experiments

[`bench/frontier.c`](bench/frontier.c) and [`bench/determinism.c`](bench/determinism.c) test ideas from the project notes on the same 4-vCPU cloud Xeon:

| Experiment | Result |
|---|---|
| **Packed 2-bit output** (2.25 B/row vs 3 B/row) | 1.04× faster than u8 output; count-only 1.21×. On a core-bound machine, packing shifts eat most of the byte savings. On memory-bound parts it should help more (untested prediction). |
| **256-lane consensus words** (256 × 2-bit verdicts per 64 B word) | **6.6e10 lane-verdicts/s** streamed from DRAM, 9.4e10 cache-resident, on 4 cores. |
| **Determinism** | Identical output hash across 7 builds: gcc and clang, -O0 and -O3, SSE, AVX2 and AVX-512. |
| **Compressibility** of the tables | The 64 KB 2-bit table compresses to **384 bytes** with xz; a random control doesn't compress. |

What these show:

- **Packed verdict words are the densest way to move decisions.** A 64-byte word carries 256 verdicts (0.25 B/verdict), about 8× the verdicts per byte of the per-decision kernel. The "1.4 trillion/s" AVX-512 figure for a Ryzen 9950X can't be fed from memory, though: its DDR5 streams 89.6 GB/s ÷ 64 B × 256 ≈ 3.6e11 lane-verdicts/s.
- **64 KB is not a lower bound on the policy.** A linear policy's real information is its parameters (w, b, cutpoints), a few bytes. For policies like that, ship the parameters and compute, which is also faster (see above). A table earns its place only when the policy doesn't reduce to a formula: a fitted non-linear policy, learned exceptions, or the 32-lane joint word.

---

## Latency: Where Each Decision Should Run

The throughput records are for big batches. A live agent asks for decisions roughly one at a time, and there the answer flips.

**Host ↔ GPU round trip (4 bytes), same hardware, three designs:**

| Design | Round trip |
|---|---|
| `cudaMemcpy` H2D + launch + D2H | 9.5 µs |
| Zero-copy (kernel reads mapped host memory), still a launch | 5.1 µs |
| Persistent kernel polling a mapped flag | **1.7 µs** |

That's a 5.5× spread from software design alone. HTTP JSON for the same decision takes 1.56 ms. Each stage of a request path adds its own latency, so the fix is to remove stages, not just speed them up.

**CPU vs GPU crossover** for gathers from the same 32 KiB table: the CPU wins by up to 19× below the crossover, and the GPU wins by up to 31× above it.

| Model | Formula |
|---|---|
| CPU | time ≈ N / 17e9 |
| GPU, with launch | time ≈ 2.8 µs + N / 100e9 → crossover at **N ≈ 57,000** |
| GPU, persistent kernel (1.7 µs) | crossover at **N ≈ 35,000** (derived) |

**Per-call latency on the CPU** ([`bench/small_batch.c`](bench/small_batch.c), 4-vCPU cloud Xeon):

| Decisions per call | 1 thread | OpenMP region per call |
|---|---|---|
| 1 | **6.2 ns** | 2,390 ns |
| 1,000 | 270 ns | 1,436 ns |
| 4,096 | 1.1 µs | 1.6 µs |
| 16,000 | 4.3 µs | **2.5 µs** |
| 262,144 | 72 µs | **20.7 µs** |

- **A single decision, in-process on one thread, takes 6.2 ns.** That's ~270× faster than the best GPU round trip and ~250,000× faster than HTTP JSON.
- **Starting a parallel region costs ~1.4–2.4 µs**, about the same as a GPU round trip, so one thread wins up to **~7,000 decisions per call**. A persistent thread pool would lower that point.

**Routing rule.** The decision layer should pick its own unit by batch size:

| Batch size | Unit |
|---|---|
| Below ~7k | One thread, in-process |
| ~7k to ~35k | All CPU cores |
| Above ~35k | A persistent GPU kernel |

The exact cutoffs depend on the machine. The CPU and GPU crossover figures here come from different machines, so measure both on the same host before trusting the numbers.

![Latency ladder](images/latency-ladder.jpg)
![CPU vs GPU crossover](images/cpu-gpu-crossover.jpg)

---

## The Transport Tax, Decomposed

One decision per round trip (4-byte request, 8-byte response), five transports, same machine. Measured on nitro (i5-13420H), and replicated with [`bench/ipc_ladder.c`](bench/ipc_ladder.c) on a 4-vCPU cloud VM:

| Transport | nitro | Added time (share of total) | Cloud VM |
|---|---|---|---|
| S0 direct function call | 9.3 ns | — | 2.3 ns |
| S1 shared-memory ring, cross-core | 116 ns | +107 ns (1%) | 213–365 ns |
| S2 AF_UNIX socket | 3,237 ns | +3,121 ns (39%) | 42–45 µs |
| S3 TCP loopback, binary | 6,960 ns | +3,723 ns (47%) | 51–54 µs |
| S4 HTTP/1.1 + JSON, keep-alive | 7,948 ns | +988 ns (12%) | 55–58 µs |

- **The kernel boundary is the transport tax.** Sockets plus TCP are 86% of the time on nitro and ~85–95% on the VM. HTTP + JSON together are ~12% with a 4-byte payload; bigger payloads raise that share.
- **Shared memory is the fix that holds on any machine.** A mapped ring is 28× faster than an AF_UNIX socket on nitro and ~200× faster on the VM, where system calls cost ~13× more. It's also 68× faster than minimal HTTP.
- **In production, the framework costs more than everything above combined.** A minimal C HTTP server answers in 7.9 µs, but the production `/v1/decide` endpoint takes ~1,560 µs, about 200× more. About 99.5% of the production cost is the server framework and runtime, not the kernel, TCP or JSON.

![Transport ladder](images/transport-ladder.jpg)

---

## Open Question: the CMP 170HX's ~184 GB/s plateau

On the CMP 170HX, streaming kernels reach 939–1,227 GB/s. The multi-model and 2-bit gather kernels plateau near **184 GB/s**: 181.2 GB/s at M=64, 178.7 at M=32, and 182.5–183.8 on the 2-bit wall test. Some kernels go well past it (decide_z at 542 GB/s, z-space at 507–521 GB/s). The cause hasn't been profiled yet.

**The card.** The CMP 170HX is a full GA100 die (the A100's silicon) sold as a mining-only part. Stock firmware cuts memory geometry, trains PCIe at Gen1, and throttles SM issue through the SS0/SS1 registers. Mine runs a community unlock: original [cmpunlocker](https://github.com/amoghmunikote/cmpunlocker) by amoghmunikote; Gen2 recipe by abobasixseven and luannanxian; exploit chain by Jon Pry ("A Canary in the Crypto Mine"), bendy2, d3dx9 and others. The unlock restores full SM issue, 1410 MHz compute and up to 40 GB of addressable memory over PCIe Gen2 x4. Whether every benchmark here ran after the unlock still needs confirming.

Candidate explanations, ranked:

1. **Sector waste on scattered reads.** Every DRAM access moves a whole 32-byte sector. A gather that uses only ~4 bytes of each sector wastes 7/8 of the traffic. At the card's ~1.47–1.49 TB/s peak, that caps useful bandwidth at 1,472 ÷ 8 ≈ **184 GB/s**, matching the plateau. It would also explain why all three plateau kernels sit at 178–184 GB/s regardless of M. *Test:* in Nsight Compute, compare `dram__sectors_read.sum × 32` with the computed 181 GB/s. About 8× more means this is the cause.
2. **Instruction issue, not memory.** The CMP 170HX has the most bandwidth per integer op of any card here. That would also explain its 1.02× arithmetic cost (highest), why 4-bit packing slows only it (its integer-op rate stays ~3.7–3.8e12/s packed or not), and why grid tuning helped only it. Stock firmware throttles SM issue by about half; if a benchmark ran before the unlock, this becomes likely. *Test:* if the sector counts match the computed bytes, lock the core clock at several values (`nvidia-smi -lgc`). If throughput follows the clock, it's issue-bound.
3. **L2 effects on gathers** (M × 64 KB = 2–4 MB of tables). *Test:* sweep table size from 0.5 to 16 MB and look for a knee.
4. **Slow atomics on this SKU**, consistent with the 1.74× from 8× fewer atomics. *Test:* per-block partial sums instead of atomics.
5. **A residual firmware throttle.** *Test:* an L2-resident bandwidth microbenchmark.

**Confirm the unlock state first:** `nvidia-smi --query-gpu=clocks.max.sm,memory.total --format=csv`. 1410 MHz plus 40,960 MiB on a 10 GB card means unlocked.

Two related oddities:
- **Spec figure.** If the true peak is ~1.47–1.49 TB/s, the CMP 170HX "% of spec" figures above, which use 1.33 TB/s, are overstated by ~10%.
- **Read-only stream.** It reaches only 70% of the 1.33 TB/s figure, while read + copy reaches 97%. That fits a limit on reads in flight. *Test:* 128-bit vector loads with unrolling.

---

## The Design: Lanes, Tables, and the Verdict Word

- **State:** Trust (256) × Risk (256) × Nu (2) × Un (2) = 2¹⁸ = 262,144 cells.
- **One expert lane** at 2 bits per cell = **64 KB**. `00` approve, `01` deny, `10` escalate.
- **The verdict word:** 32 lanes × 2 bits = one u64 (4³² = 2⁶⁴). A joint table mapping every state to its full 32-lane word is 262,144 × 8 B = **2 MB**. That fits in L2/L3 on every part tested, but not in GPU shared memory.
- **Fitting:** each lane is a linear score z = w·x + b fit by IRLS logistic regression, with an escalation band (lo, hi) in u8 z-space. Per-lane Neyman-Pearson / Fisher LDA derivation is the planned refinement; under Gaussian class-conditionals, the linear z is the log-likelihood ratio.
- **Expert-0, `readonly_recon`:** w = (0, −1, 0, 0, 0), b = +2.3, a pure anti-risk projection that escalates on z ∈ [118, 170). Built and verified on live data. The other 31 lanes have a working build pipeline (below) but are fit only on synthetic data so far.
- **Learning loop:** each lane refits only on outcome receipts from rows it fired on.
- **Wave 1 / Wave 2 tool schema (design, not yet measured):** the agent LLM first classifies intent into four states (recon / read / write / test), then fills closed arguments for that intent only. The table then gates the call. How strong the guarantee is depends on whether the decoder enforces the schema (grammar-constrained decoding) or only the prompt does.

---

## All 32 Lanes

[`bench/lanes/`](bench/lanes) builds the whole swarm from data.

1. **Spec** ([`lanes.example.json`](bench/lanes/lanes.example.json)): each lane lists the tools it owns and the features it may use. Lane 0 is Expert-0 (risk-only, trust-blind). Lanes 1–31 are an example roster grouped by Wave-1 intent, to be replaced with the real domains.
2. **Fit** ([`build_lanes.py`](bench/lanes/build_lanes.py)): IRLS logistic regression per lane on the rows for the tools it owns. Approve/deny bands are set so each side agrees with the LLM label at ≥ 99% on that lane's rows; everything else escalates.
3. **Compile:** lanes become 16.16 fixed-point integers (`lanes.h`), plus the 2 MB joint table mapping each of 2¹⁸ states to its 32-lane u64 verdict word (`lanes.bin`), plus per-tool ownership masks (`tools.h`).
4. **Arbitrate and verify** ([`arbitrate.h`](bench/lanes/arbitrate.h), [`lanes_kernel.c`](bench/lanes/lanes_kernel.c)): per tool call, any owning lane with the unused code `11` → deny (fail closed); any owning lane that denies → deny; otherwise any that escalates → escalate; otherwise approve. A tool no lane owns escalates. These are four bitwise operations on the verdict word.
5. **No empty slots:** a slot with no tools, no features or too few log rows to fit would compile to a lane that only escalates. `build_lanes.py` lists every such slot and writes nothing unless given `--allow-empty`, and `lanes_kernel.c` will not compile while `lanes.h` marks any slot empty (override: `-DALLOW_EMPTY_LANES`). `lanes.h` also records the SHA-256 of the spec it was built from, and the kernel prints it.
6. **Auto-pick per machine** ([`lanes_gate.h`](bench/lanes/lanes_gate.h)): on start the gate checks the compiled lanes and the table against the 64-bit reference on all 262,144 states, drops the table if any state differs, then times table lookup against computing the lanes directly, for batches and for single calls, and uses whichever is faster on that machine. `LANES_GATE=table` or `LANES_GATE=compute` skips the timing. Both paths share `arbitrate.h`, so the unused code still denies either way.

```sh
cd bench/lanes
python3 build_lanes.py --spec lanes.example.json --log toolcalls.jsonl --out build   # or --synthetic
gcc -O3 -march=native -fopenmp -I build -I . lanes_kernel.c -o build/lanes_kernel && build/lanes_kernel build/lanes.bin
gcc -O2 -I . test_arbitrate.c -o build/test_arbitrate && build/test_arbitrate   # merge-rule test
sh test_empty_slots.sh                                                         # empty-slot test
gcc -O2 -fopenmp -I build -I . test_gate.c -o build/test_gate && build/test_gate build/lanes.bin   # both paths agree
```

**Results** (synthetic tool-call log of 40,000 rows; 4-vCPU cloud Xeon):

- **Bit-exact across languages:** 0 / 262,144 states differ between the C integer lanes and the Python-compiled table, and 0 of 67 million arbitrated tool calls differ.
- **Lanes are accurate where they decide:** each lane agrees with the LLM label on 98.8–99.4% of the calls it decides itself and escalates the rest. On synthetic data, this demonstrates the pipeline, not real accuracy.
- **Full 32-lane arbitration runs at 3.6–4.3e8 tool calls/s** from the table.

**When the table pays:**

| Lanes evaluated | Best arithmetic (vectorized) | 2 MB table read | Winner |
|---|---|---|---|
| 1 | 2.07e9/s | 0.86e9/s | arithmetic, 2.4× |
| 2 | 1.43e9/s | 0.96e9/s | arithmetic, 1.5× |
| 4 | 1.01e9/s | 1.03e9/s | tie |
| 8 | 0.68e9/s | 1.18e9/s | table, 1.7× |
| 32 | 0.21e9/s | 0.98e9/s | **table, 4.75×** |

Arithmetic cost grows with every lane, while the table costs one memory read no matter how many lanes it holds. **Compute a single policy; look up a swarm.** The crossover is around 4 lanes.

---

## The Next Experiment: Answering States Never Seen Before

The 64.4% hit rate is the ceiling for exact-match lookup, so the remaining ~36% of decisions are first sightings. That's where judgment is still required, and the open question is how many of them a cheap fitted formula can answer the way the LLM would.

[`bench/generalize.py`](bench/generalize.py) replays a decision log in time order. Repeats go to the exact-match table. Each first sighting is answered by a fitted formula: a multinomial logistic lane fit by Newton/IRLS on everything seen so far. It's answered only when the formula is confident; otherwise it escalates to the LLM. The script reports:

- coverage and agreement with the LLM's own label;
- LLM calls per decision;
- mean latency.

It also reports **agreement on repeats**: how often the LLM labels the same state the same way. That caps the agreement any method can reach.

```sh
python3 bench/generalize.py --log decisions.jsonl --trust trust --risk risk --nu nu --un un --label verdict
python3 bench/generalize.py --synthetic   # shape-matched demo
```

**Synthetic demo only, not evidence:** 24,477 rows, 8,683 distinct states, 64.5% ceiling, 3% label noise. There, gating at p ≥ 0.8 answers 81% of first sightings at 97.6% agreement, and LLM calls per decision fall from 35.5% to 7.8%.

**The real test** is to run it on the 32,337-row log.

---

## Where This Goes

These are next experiments, not results.

- **Replace the example roster with the real 31 domains**, fit them on the real tool-call log, and measure the arbitrated verdicts against the LLM on live traffic.
- **Close the table gap.** Vector byte-shuffle lookups (AVX-512 `VPERMB`/`VPERMI2B` over table slices) on CPU, and shared-memory staging on GPU, to make table lookups as cheap as the arithmetic.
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

**One-card gap decomposition (CMP 100-210)**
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
| [`CMP100-210xFULLTENSORSxGEN3x1`](https://github.com/mintoriakamoto/CMP100-210xFULLTENSORSxGEN3x1) | CMP 100-210 unlock: FP16 tensor ~6 → 87.0 TFLOP/s, HMMA latency ~512 → 36.8 cycles, PCIe Gen1 → Gen3 x1 (4.1×); builds on CmpUnlocker (Brazzo978) and duggasco |
| [`hercules`](https://github.com/mintoriakamoto/hercules) | Agent and LLM-serving work on the fleet (its throughput figures come from its own docs and haven't been re-measured here) |
| [`tenselerate`](https://github.com/mintoriakamoto/tenselerate) | llama.cpp fork |
| [`vecpool-sha3-256t-miner`](https://github.com/mintoriakamoto/vecpool-sha3-256t-miner) | SHA3-256T CUDA miner |
| [`Strata`](https://github.com/mintoriakamoto/Strata) | Fork of Niko1221/Strata (RDNA3 inference engine); upstream work, not mine |

## License

GPL-2.0

---

*Jonathan Cook · Independent research · 2026*
