# The Boundary Ladder

**Every speedup is the elimination of a boundary. The boundaries are finite, each has a measured
price, and therefore the maximum speedup available to any system is computable before you write
any code.**

This is a measurement project: 55 benchmarks, 41 notes, a 192-row evidence ledger, 34 tests, on
one machine. Every number traces to a script in `bench/`. Eighteen bugs were found and fixed
during the work, five of which had produced numbers that looked *better* than the truth — those
are in [Corrections](#corrections).

Hardware: RTX 4050 Laptop (20 SM, 5.64 GiB, 24 MiB L2, sm_89), i5-13420H (8C/12T, 40 KiB L1d,
1.25 MiB L2/core, 12 MiB L3), CUDA 12.6.

---

## 1. The one rule

```
cost  ≈  product of the boundaries crossed
```

Not FLOPS. Not bytes. **Boundaries.** Every rung of every hierarchy in this repo behaves this
way, and the rungs are 10–200× apart, which is why the product explodes so fast.

**This is a heuristic, not a law.** It is measured on one machine, its prices were taken at
different parallelism depths (`notes/RATIO_TRAP.md`), and the one place it was tested as a
*predictor* it landed 3 of 5 within 7% and missed the other 2 by 34%. It is good for deciding
what to try next and for falsifying a claim that is orders of magnitude out. It is not a
substitute for measuring your own machine.

## 2. The complete ladder

One 4-byte round trip, worst to best, all measured on this machine:

| boundary | cost | × DRAM | source |
|---|---:|---:|---|
| device round trip, `cudaMemcpy` | **9,500 ns** | 49.2× | `zerocopy_cliff.cu` |
| HTTP/1.1 + JSON, TCP loopback | **7,948 ns** | 41.2× | `ipc_ladder.c` |
| TCP loopback, binary | 6,960 ns | 36.1× | `ipc_ladder.c` |
| AF_UNIX socket | 3,237 ns | 16.8× | `ipc_ladder.c` |
| device round trip, persistent kernel | **1,700 ns** | 8.8× | `zerocopy_cliff.cu` |
| DRAM | 193 ns | 1.00× | `latency_ladder.cu` |
| cross-core cache line (`/dev/shm`) | 116 ns | 0.60× | `ipc_ladder.c` |
| L2 | 78 ns | 0.40× | `latency_ladder.cu` |
| SMEM | 26.0 ns | 0.13× | `latency_ladder.cu` |
| L1 | 12.9 ns | 0.067× | `latency_ladder.cu` |
| register | ~0 | ~0 | `keccak_bench.cu` |

Note the two rungs below DRAM: **a cross-core cache line (116 ns) is cheaper than a DRAM access
(193 ns)**, and shared memory (26 ns) is 7.4× cheaper. The hierarchy does not stop at DRAM.

The same ladder on the CPU: L1 **1.09 ns**, L2 **5.07 ns**, L3 20–95 ns, DRAM **98 ns**.

**The CPU is faster at every level of latency. The GPU wins on width.** That single sentence
explains why the "which unit" question has no universal answer.

## 3. Three results that contradict conventional wisdom

### 3.1 The ratio trap

Same kernel, same table, only ILP depth changes (`cpu_cliff_ab.c`, 12 threads):

| chains/thread | absolute G/s | reported speedup |
|---:|---:|---:|
| 1 | **0.093** | **17.18×** |
| 16 | **0.353** | **7.75×** |

**3.8× more throughput at 0.45× the reported gain.** The ratio is `far_latency /
near_throughput`, and latency is hideable while throughput is not. So the reported number is
maximised by removing parallelism — which makes the program slower.

Everyone publishes the ratio. The ratio is maximised at the slowest configuration.

### 3.2 Serial vs parallel decides whether placement pays

| algorithm | dependency | measured gain from placement |
|---|---|---:|
| keccak-f1600 | 24 serial rounds | **14.20×** |
| Threefish | 72 serial rounds | **16.04×** |
| SHA-256 | 64 serial rounds, no spill | **1.033×** |
| decision gather | independent rows | **3.79×** |
| phi-2 decode | serial attention | 1.26× left |

**Serial algorithms get 14–90× from placement. Parallel ones get 1–4×.** Same hardware, same
caches, same technique. SHA-256 got 1.033× on the identical rewrite that gave keccak 14.2×,
because SHA-256 had no spill to remove.

This is the variable the whole field omits: **classify by dependency depth before optimising.**

### 3.3 JSON is 2% of the transport tax

The industry says the transport tax is serialisation. Measured (`ipc_ladder.c`):

| boundary | multiple | share of total |
|---|---:|---:|
| cross-core coherence | 12.5× | 37% |
| **syscall** | **27.9×** | **49%** |
| TCP stack | 2.15× | 11% |
| **HTTP + JSON** | **1.14×** | **2%** |

A decade of protobuf, gRPC, MessagePack and zero-copy serialisers compete for the **2%**. The
kernel boundary is **86%**. Replacing the socket with a mapped ring buffer buys 28×; replacing the
serialiser buys 1.14×.

## 4. Two widely-held ideas that are dead here

| claim | measured |
|---|---|
| "use CPU + GPU together for the sum of their bandwidth" | **1.11× max, at a 10% CPU share.** 50/50 is **3.4× worse** than the GPU alone (`hetero_split.cu`) |
| "a lookup table accelerates hashing" | break-even is **2–4 ops per lookup**; keccak's chi is 2 ops, DAG traversal is DRAM-bound (`lut_breakeven.cu`) |

Contention is one-way: the CPU loses **23%** of its bandwidth to the GPU; the GPU loses **1%** to
the CPU. Unequal units do not compose — the slow one sets the wall clock.

## 5. The ceiling calculator

The price list makes claims falsifiable. `bench/ceiling.py` takes a claim and the boundaries the
claimed system crosses, and reports **how far** the claim is from physical:

| claim | verdict |
|---|---|
| 15,500,000× faster than HTTP | **16,793× above the ceiling** — category error |
| 2,433e9 dec/s at 2 B/dec | **1.09× above** — arithmetic error; max honest **2,230e9** |
| 1.25e12 rows/s at 2 B/row | **13.02× above** GPU DRAM |
| 19 TB/s shared memory | **9.09× above** measured 2,090 GB/s |

**Distance is diagnostic:** ≤1.1× is an arithmetic error, 2–15× is a measurement error, >100× is
a category error. That distinction — correctable vs measuring-something-else — is what a
technical audit actually needs.

**Total dynamic range of this machine: 4.1 × 10⁶×.** Any single-machine claim above that is
impossible without new hardware.

## 6. What is proven, and what is not

**Proven on this machine, reproducible:**

- the ladder, every rung, with a script
- the two residency cliffs (table ≤ 64 KiB in L1, input ≤ 24 MiB in L2)
- serial vs parallel as the controlling variable for placement gain
- the transport decomposition (syscall 49%, JSON 2%)
- the heterogeneous split ceiling (1.11× at 10%)
- the ceiling calculator's verdicts

**Not proven:**

- **That the law transfers across hardware.** One GPU, one CPU. The *positions* of the cliffs are
  hardware-specific; the *law* should be universal, but I cannot test that here and will not claim
  it.
- **Independent replication.** None.
- **Any end-to-end case where an audit found 10×+ and it was fixed.** The method is validated on
  microbenchmarks, not on a production system.
- **The paper.** `notes/PAPER_AUDIT.md` concludes the draft that circulated is not submittable:
  five fatal errors in the abstract, no references, no methodology, no variance. The honest paper
  is narrower and is not written.

## 7. What it is worth

**Not a product.** The software in this repo is benchmarks, not an engine.

**It is an audit method with a measured price list.** The deliverable is one sentence about a
company's system:

> Your inference endpoint takes 7.9 µs per decision. The decision itself takes 9 ns. 88% of what
> you pay for is the kernel boundary. Your JSON layer is 2% of it. Replacing the HTTP layer buys
> 1.14×; replacing the socket with a mapped ring buffer buys 28×.

That is a 20-minute measurement, it is falsifiable, and it is the same answer on every service
that uses HTTP to talk to something on the same machine.

**What would make it serious:** replication on HBM hardware, one production case study, and
independent review. None of those exist yet, and the notes say so.

---

## Corrections

**Every number I got wrong, I got wrong in the direction of looking better.** Five out of five.
That is a systematic bias, not noise — each time there was a choice between a flattering number
and a correct one, the flattering one shipped and the check happened later, if at all.

| published | corrected | cause |
|---|---|---|
| input u32→u16 **4.08×** | **1.50×** | cold start absorbed the clock ramp |
| "decisions ~**70,000×** cheaper" | **69×** | wrong denominator |
| CPU **60.75×** DRAM→L1 headroom | **7.75×** at realistic ILP | unamortised vs amortised |
| concurrent hetero **19.73 GB/s** | **37.6 GB/s** | divided 2 buffers by 1 buffer's bytes |
| "**64 KiB** LUT" | **2 KiB** | the artifact was never that size |
| lanecell **150×** | **1.25×** | loop-invariant code motion |
| llama decode **12.87 tok/s** | **85.73 tok/s** | GPU contended, 6.7× low |

### The mechanism error, which is the worst of them

For most of this project the headline result — keccak at **14.2×** — was explained as "the state
array spills to local memory; use 25 named scalars." **That explanation is wrong.**
`bench/keccak_chain.cu` shows a `uint64_t s[25]` indexed with compile-time constants gets
**0 bytes of stack** and lives in registers. No array, no spill.

The real cause was one line: `int j = PI[i]; s[j] = ...` — a **runtime index** through a lookup
table. Unroll the index arithmetic and the 14.2× disappears. The array form costs 1.86× when
resident; the 200-byte frame was the runtime index, not the declaration.

`notes/PER_ALGO.md` and `notes/TRANSFER_MATRIX.md` were written around the wrong mechanism.
`notes/STACK_FRAME_IS_THE_SIGNAL.md` is the correction.

### Two claims that were stated as laws and are not

1. **"The predictive law"** — 3 of 5 tests within 7%, **2 miss by 34%**. That is a fit with
   failures. Demoted to a heuristic in `notes/PREDICTIVE_LAW.md`, with the three reasons it does
   not qualify written at the bottom of that file.
2. **"Wins don't compose"** — generalised from one experiment where four *different* levers
   multiplied to 105× and measured 6.16×. The keccak chain then showed wins **do** compose across
   identical serial stages (1.86× → 2.77× as depth grew). Both directions were stated as
   universals from a single case.

### What is genuinely right

- **Every ledger row has a source file.** That is why the errors above were findable at all.
- **Prediction caught everything; process caught nothing.** Every real bug was found by a number
  disagreeing with an independent estimate — never by reviewing the code.
- **The corrections section is the credential.** It is the only part of this repo that
  demonstrates the author checked their own numbers.

Full list of eighteen bugs: `notes/CORRECTION_13.md`, `notes/AUDIT.md`, `notes/AUDIT3.md`,
`notes/RATIO_TRAP.md`, `notes/HETERO_SPLIT.md`, `notes/STACK_FRAME_IS_THE_SIGNAL.md`.

---

## Layout

```
bench/     55 benchmarks — CUDA, C, Python. Every number in this file comes from here.
notes/     41 notes — one per finding, each with method, data, and limitations.
results/   what_i_did.csv (192 rows, every figure with its source file) + raw outputs.
screen/    the coin-feasibility screeners built on the same model.
lib/       coinmodel.py — the shared constants, with tests.
tests/     34 tests. `python3 -m pytest -q`
```

Start with `notes/BOUNDARY_LADDER.md`, `notes/TRANSPORT_DECOMPOSED.md`,
`notes/RATIO_TRAP.md`, `notes/HETERO_SPLIT.md`, `notes/CEILING_ORACLE.md`.

## Reproduce

```
cd coretex/bench
python3 guard.py status          # refuse to measure a contended GPU
nvcc -O3 -arch=sm_89 -o /tmp/ll latency_ladder.cu && /tmp/ll
gcc -O3 -march=native -fopenmp -o /tmp/ipc ipc_ladder.c && /tmp/ipc 30000
nvcc -O3 -arch=sm_89 -o /tmp/zc zerocopy_cliff.cu && /tmp/zc
nvcc -O3 -arch=sm_89 -Xcompiler -fopenmp -o /tmp/hs hetero_split.cu && /tmp/hs 536870912 7
python3 ceiling.py --list
```

`guard.py` exists because two published benchmarks were taken while a miner ran at 100% GPU
utilisation. They were void, and nothing about them looked wrong. **Prediction caught everything;
process caught nothing.**
