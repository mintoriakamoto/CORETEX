# CORETEX
### Cache-Only Real-Time Execution of Tabular Experts

**The 64 KB Decision Layer:** 2-bit experts packed into a u64, resident in cache, past the DRAM wall. 682 billion decisions/s on a repurposed crypto-mining card, 991 billion on a Tesla V100, and 21 billion on a 2013 laptop.

> A 2013 Haswell laptop CPU (i7-4910MQ, DDR3, no AVX-512) makes **21.29 billion decisions per second**.
> A Tesla V100 makes **991.2 billion**.
> The whole policy is a **64 KB table**, so it lives in cache, and on every GPU tested the arithmetic costs **1.00–1.02×** a plain memory copy.

CORETEX distills an LLM's judgment into a 2-bit lookup table (2¹⁸ = 262,144 cells = 64 KB). The LLM is the teacher and runs offline. The table is the runtime: an 18-bit state goes in, a packed verdict word comes out (`00` approve, `01` deny, `10` escalate), and the result is bit-exact on every CPU and GPU.

It is not a compressed LLM. It doesn't generate text. It is a deterministic decision router for questions that fit in a small state space, such as "may this agent run this tool call?", answered in nanoseconds.

---

## The Discoveries

Ranked by strength of evidence. Every number below was measured on real hardware; screenshots are in [Evidence](#evidence).

### 1. The arithmetic is free

The same kernel was run three ways on five GPU architectures: read only, read + copy, read + decide. Turning a copy into a decision costs almost nothing:

| Card | Arithmetic cost (copy → decision) | Output removal gain |
|---|---|---|
| CMP 170HX | 1.02× | 1.26× |
| Tesla V100 | 1.01× | 1.53× |
| RTX 3060 | 1.00× | 1.50× |
| GTX 1660 Ti | 1.00× | 1.59× |
| RTX 2080 Ti | 1.01× | 1.99× |

The decision logic (shift, gather, pack, mask) hides entirely behind memory traffic. **The kernel is purely memory-bound. Its speed is set by bytes moved, not by math.**

### 2. Bytes per decision set the speed, and the output write is the lever

Since the math is free, the only thing left to cut is bytes. The overlooked cost is the **output write**:

- **GPU:** replacing the per-decision u8 output with a count gave **1.26–1.99× more throughput** on all five cards.
- **CPU:** halving output from 2 bytes to 1 byte per decision **doubled throughput**: i5-13420H 16.10 → 32.28 billion/s, i7-4910MQ 10.95 → 21.29 billion/s.
- **Packing has a floor:** on the CMP 170HX, packing below 2 bits made it slower (4-bit cells at 1 B/dec: 347.5e9/s vs 408.6e9/s, 0.85×), because unpacking cost more than the bytes saved. 2 bits is the measured optimum there.

### 3. Speed is set by which memory tier holds the table

Reconciling every kernel against its bytes per decision shows each one sitting at the bandwidth wall of whichever tier it lives in. On the CMP 170HX (measured DRAM wall: 184 GB/s):

| Kernel | Decisions/s | Bytes/dec | Implied bandwidth | Regime |
|---|---|---|---|---|
| decide_z | 433.7e9 | 1.25 | 542.1 GB/s | L2, **2.9× the DRAM wall** |
| z-space | 416.6e9 | 1.25 | 520.8 GB/s | L2 |
| decide_multi M=16 | 703e9 | 0.312 | 219.7 GB/s | L2 |
| decide_multi M=64 | 682e9 | — | 181.2 GB/s | DRAM, **98.5% of wall** |
| decide_multi M=32 | 635.2e9 | — | 178.7 GB/s | DRAM, 97.1% of wall |
| 2-bit wall | 81.7e9 | 2.25 | 183.8 GB/s | DRAM |

Other parts:
- **Tesla V100** z-space: 546–586e9/s × 1.25 B ≈ 700 GB/s of a ~900 GB/s HBM2 bus.
- **i7-4910MQ:** 21.29 GB/s of a 25.6 GB/s peak = **83%**.
- **Ryzen 9950X:** 53.27 GB/s of 89.6 GB/s = **59%**.

**Every kernel on every part is bus-bound.** Once the table fits in L2 or L3, the work never touches DRAM for the table at all.

### 4. 64 KB runs fast on any silicon, including e-waste

Because the table fits in cache, raw core speed and bus width matter more than how new or expensive the chip is.

**CPU** (OpenMP, `-O3 -march=native -fopenmp`, verified exact):

| CPU | Year | L3 | Decisions/s | Output |
|---|---|---|---|---|
| Ryzen 9950X (AVX-512) | 2024 | 32 MB | **53.27 billion** | 1 B/dec (4-bit packed) |
| i5-13420H | 2022 | 12 MB | **32.28 billion** | 1 B/dec |
| Xeon E5-2699 v4 | 2016 | 55 MB | **28.55 billion** | 2 B/dec |
| i7-4910MQ | 2013 | 8 MB | **21.29 billion** | 1 B/dec |

**GPU** (Triton, in-process):

| GPU | Kernel | Decisions/s |
|---|---|---|
| Tesla V100 | multimodel M=128, config (128,2,3) | **991.2 billion** |
| CMP 170HX (mining card) | count-only, BLOCK=8192 | **697.5 billion** |
| CMP 170HX (mining card) | 2-bit multimodel M=64 | **682 billion** |
| Tesla V100 | z-space (256,2,2) | 546–586 billion |
| RTX 3060 | count-only | 164 billion (92% of spec bus) |
| GTX 1660 Ti | count-only | 130 billion (92% of spec bus) |
| RTX 2080 Ti | count-only, card stuck at 645 MHz | 14 billion (faulty card) |

The CMP 170HX is a crippled mining-only card that sells used for a fraction of a datacenter GPU's price, and it runs the table at 682–697 billion/s.

### 5. Bit-exact on every part

- **0 / 65,536 mismatches** between the CPU and GPU kernels on every card tested.
- **Expert-0 (`readonly_recon`) on 100,000 live records:** the LUT path (one gather per row) and the compare kernel produce **equal verdict bits**. Approve 69.4%, escalate 30.6%, deny 0.0%.

Determinism makes the verdict reproducible and auditable. Any CPU↔GPU disagreement points to a hardware or build fault, not to model randomness.

### 6. Grid size decides which memory tier the table lands in

On the CMP 170HX, retuning the Triton grid from `(1024,4,3)` (~146,000 programs) to `(8192,1,1)` (~18,300 programs) cut atomic traffic and staged the table in shared memory: **1.74× faster**. On the V100, multimodel tuning `(128,1,2)` → `(128,2,3)` took 940.6 → 991.2e9/s (+5.1%).

Verified configs: multimodel `(128,2,3)`, z-space `(256,2,2)`, binary 2-bit `(256,2,2)`, choice `(512,1,1)`, score `(1024,2,2)`.

### 7. The interface costs more than the work

Same engine, different doors:

| Interface | Throughput |
|---|---|
| `POST /v1/decide` (HTTP JSON) | 640/s |
| `POST /v1/decide/batch` | 0.98 M/s |
| `POST /v1/decide/binary` | 504 M/s |
| HTTP resident sessions | 3,879 M/s |
| In-process GPU kernel (V100) | 991.2 billion/s |

A single JSON request spends **~1,560 µs of overhead around ~1 µs of work (99.94% overhead)**. Binary over the same HTTP server is ~790,000× the JSON path. The ladder from JSON to in-process spans more than nine orders of magnitude.

### 8. The method: LLM as compiler, table as runtime

1. **State space:** Trust (256) × Risk (256) × Nu (2) × Un (2) = 262,144 cells.
2. **Teach:** a large model labels scenarios offline.
3. **Fit:** each expert lane is a linear discriminant fit by IRLS, with escalation bands set by Neyman-Pearson cutpoints in u8 z-space. Example, Expert-0 `readonly_recon`: w = (0, −1, 0, 0, 0), b = +2.3, a pure anti-risk projection that fires its escalation band on z ∈ [118, 170).
4. **Compile:** write 2-bit verdicts into the 64 KB table. 32 lanes × 2 bits pack into one u64 verdict word.
5. **Verify:** check the LUT path against the compare kernel, bit for bit.

Expert-0 is fully built and verified. The other 31 lanes follow the same template.

**Wave 1 / Wave 2 tool schema:** the agent LLM first classifies intent into four states (recon / read / write / test), then fills closed arguments for that intent only. The table gates the result, so tool calls go through a fixed, auditable policy instead of free text.

### Also measured

- **KLS kernel:** replacing 64 arithmetic compares with a single u64 L1 gather gave **3.82×**, reaching **2.43 trillion checks/s** with zero shared-memory spills.
- **Fleet runs:** cluster pipeline 4.3 M/s (one CPU) → 24.7 M/s (3 CPUs) → 197.8 M/s (+ RTX 4050). The full-fleet kernel aggregate across 4 GPUs + CPU reached 1.252 trillion rows/s (108.2 quadrillion/day). The pipeline and kernel figures measure different paths, so don't compare them directly.

---

## Where This Goes

These are next experiments, not results yet.

- **AI agent guardrails.** Check every tool call against a fixed, signed, diffable policy in nanoseconds. Text in a prompt can't rewrite the table.
- **FPGA build.** 64 KB = 512 Kbit fits in the block RAM of a ~$150 Artix-7 (XC7A35T: 1,800 Kbit). Lookups take one cycle at ~400–500 MHz, giving fixed nanosecond latency at around a watt. Feeding inputs fast enough is the expected bottleneck.
- **Line-rate network policy.** The table as an eBPF/XDP map for firewall and DDoS decisions before the kernel network stack.
- **Pre-trade risk checks.** The same shape as the FPGA build, aimed at a market that already pays for fixed nanosecond latency.
- **Mining + LUT on one card.** Run a mining kernel and the LUT kernel together on the CMP 170HX and measure each alone vs together. Both stream through HBM, so contention is expected. The test is how much.
- **AVX-512 wide verdicts.** 256 lanes × 2 bits in one 512-bit register. The consensus AND is one instruction; the 256 lookups feeding it are the real cost, so measure end to end.
- **Side-channel hardening.** A cache-resident table leaks through timing: which cell gets read reveals the input state. Planned mitigations are L3 partitioning (Intel CAT / AMD L3 QoS), dedicated cores with SMT off (`isolcpus`), and a constant-time variant that touches every line.

---

## Design Properties and Limits

- **State, not history.** The router needs no context window: each verdict depends only on the current 18-bit state. The flip side is that it sees nothing outside those 18 bits. Verdict quality depends entirely on how well Trust, Risk, Nu and Un are computed upstream, and whoever controls those features controls the verdict.
- **Little headroom left in hand-tuned assembly.** The DRAM-regime kernels already run at 97–98.5% of the measured wall, so PTX/SASS can't speed them up much. Any remaining gains are in the L2-resident kernels and in bytes per decision.
- **A router, not a generator.** The table answers small, closed decisions. It complements an LLM; it doesn't replace one.

---

## Evidence

Photos of live terminal sessions on the hardware above.

**Gap decomposition: arithmetic 1.01×, output removal 1.53×**
![Gap decomposition](images/gap-decomposition.jpg)

**CPU kernels, interfaces, convergent finding**
![CPU benchmarks](images/cpu-benchmarks.png)

**Expert-0 bit-exact verification on 100k live records**
![Expert verification](images/expert-verification.jpg)

**RECONCILIATION.md: L2 vs DRAM regimes, 98.5% of the 184 GB/s wall**
![Reconciliation](images/reconciliation.jpg)

---

## Related Repositories

| Repo | What it shows |
|---|---|
| [`CMP100-210xFULLTENSORSxGEN3x1`](https://github.com/mintoriakamoto/CMP100-210xFULLTENSORSxGEN3x1) | CMP tensor-core and PCIe Gen3 unlock work, 87.0 TFLOP/s |
| [`hercules`](https://github.com/mintoriakamoto/hercules) | 855.6 tok/s prefill, 357.5 tok/s aggregate (8 slots) |
| [`tenselerate`](https://github.com/mintoriakamoto/tenselerate) | llama.cpp fork |
| [`vecpool-sha3-256t-miner`](https://github.com/mintoriakamoto/vecpool-sha3-256t-miner) | SHA3-256T CUDA miner |
| [`Strata`](https://github.com/mintoriakamoto/Strata) | RDNA3 WMMA GEMM, MTP kernel stack |

## Paper

[CORETEX: Cache-Only Real-Time Execution of Tabular Experts](https://claude.ai/artifact/KRfchNvUH1j7yiHXcr8wT8)

## License

GPL-2.0

---

*Jonathan Cook · Independent research · 2026*
