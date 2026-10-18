# The Memory Ladder

**Measured costs of every level of the memory hierarchy on one machine, and where the
optimisation wins actually are.**

A measurement report. Every number here was produced by a script in `bench/` on the hardware
named, and every one is either reproducible or explicitly marked unverified. Several widely
repeated claims are measured here and found to be wrong by 9–15×; those corrections are
listed in [Corrections](#corrections).

Hardware: RTX 4050 Laptop (20 SM, 5.64 GiB, sm_89), i5-13420H (8C/12T, 40 KiB L1d,
1.25 MiB L2/core, 12 MiB L3), CUDA 12.6.

---

## The ladder

Pointer chase on a single-cycle permutation (Sattolo), dependent loads. CPU and GPU measured
separately with the same method.

| level | CPU | GPU | |
|---|---:|---:|---|
| register | ~0 | ~0 | |
| **L1** | **1.82 ns** | **12.9 ns** | CPU 7.1× faster |
| **L2** | **5.1 ns** | **78 ns** | CPU 15.3× faster |
| L3 | 20–95 ns | — | GPU has none |
| SMEM | — | 26.0 ns | |
| **DRAM** | **110 ns** | **193 ns** | CPU 1.75× faster |

**The CPU is faster at every level of latency.** The GPU wins on width — 524,288 threads
against 12 — not on speed. Every "GPU is fast" intuition in this repo started as a surprise
and ended as this table.

ALUs, measured with 8 independent accumulators: fp32 **5,372 Gops/s**, fp64 **80.6**,
int32 **696**, int64 **423**. The fp64/fp32 ratio lands on **exactly 1/64**, which is the
GA107 consumer-die spec — an independent confirmation that the harness is sound.

---

## Four measured laws

### 1. The two-cliff law

A lookup wins only if **both** the table and the input fit the level below.

| table | speedup | | input | speedup |
|---|---:|---|---|---:|
| 2 KiB | **3.79×** | | 18 MiB | **3.79×** |
| 64 KiB | 3.18× | | 36 MiB | **1.00×** |
| 256 KiB | **1.05×** | | | |

Table must fit **L1 (64 KiB)**. Input must fit **L2 (24 MiB)**. Miss either and the win is
gone. `bench/coretex_table_vs_work.py`

### 2. Register residency equals one memory level

Declaring state as **named scalars** instead of an addressable array keeps it in registers.
Measured against the independent DRAM/L1 ratio:

| kernel | array | scalars | gain | predicted (DRAM/L1) |
|---|---:|---:|---:|---:|
| keccak-f1600 | 53.75 MH/s | **761.40 MH/s** | **14.2×** | 14.3× |
| Threefish-512 | 137.53 MH/s | **2205.77 MH/s** | **16.04×** | 14.3× |
| SHA-256 | — | 2236.57 MH/s | 1.033× vs lolMiner | control |
| BLAKE3 | — | 3064.94 MH/s | 4.93× vs lolMiner | |

All digest-verified against `hashlib` or the official vector; all **0 bytes stack frame**.
The SHA-256 result is the control: it returns ~1.0× because the incumbent is already optimal,
which is what makes the other two credible. `bench/sha3_scalar.cu`, `bench/skein_array_vs_scalar.cu`

**Caveat that matters:** a stack frame is not a win. A 384-byte spill in a write-once buffer
measured **1.25×**, not 14×. What predicts the gain is how often the array is touched in the
dependent chain, not whether it spilled. `notes/LANECELL.md`

### 3. The transaction quantum is 32 bytes

Gather useful bandwidth doubles exactly as element size doubles from 1 B to 32 B:

| element | GB/s | transactions/s |
|---:|---:|---:|
| 1 B | 13.3 | 13.3e9 |
| 8 B | 106.3 | 13.3e9 |
| 32 B | 413.0 | 12.9e9 |

A **fixed 13.2e9 transactions/s of 32 bytes** — 422 GB/s of actual traffic. Consequence:
**packing a decision below 32 bytes is invisible to the hardware.** A 2-bit verdict uses 0.78%
of the sector it pays for. What helps is *contiguity*: 128 two-bit decisions in one 32-byte
sector is 100%. `bench/gather_quantum.cu`

### 4. Kernel boundaries are governed by the intermediate

A chain of 32 passes, fused vs chained:

| intermediate | boundary cost/pass | regime |
|---:|---:|---|
| 1 MB | 3.7 µs | launch-bound |
| 8 MB | 43.8 µs | still L2 |
| **24 MB** | **614 µs** | **DRAM** |

**14× jump crossing the L2 size.** The boundary is not a launch cost — it is a memory
round-trip, and it obeys the same cliff as everything else. `bench/boundary_cliff.cu`
*(contended run — see [Measurement validity](#measurement-validity))*

---

## Corrections

These are the reason to trust the rest. Each is a claim repeated widely in LLM-generated
summaries of this work, measured and found wrong.

| claim | measured | |
|---|---|---|
| "SMEM = 19,000 GB/s" | **2,085 GB/s** conflict-free, **1,253** random | wrong by **9–15×**; the theoretical ceiling on 20 SM is 5.9 TB/s |
| "Put the LUT in SMEM for 5–10×" | L1 **14.07 G gather/s** vs SMEM **2.82** | **backwards — 5× slower** |
| "SMEM latency ~20 ns" | 26.0 ns | close |
| "64-byte cache line" | **32-byte sectors** | wrong granularity |
| "i7-4910MQ 21.29e9 dec/s" | no source file exists | **unsourced** |
| "99.94% transport tax" | real gap **~500,000×** | wrong framing |

**SMEM is a staging buffer for tiled reuse, not a lookup table.** 32 banks, random indices,
~100× bank-conflict serialisation. A LUT is the worst-case access pattern for it.
`bench/lut_smem_vs_l1.cu`, `bench/smem_bandwidth.cu`

---

## The accuracy wall

Every throughput number above is a measure of speed. **Accuracy is a separate question**, and
it is the one that decides whether any of it is useful.

Table fixed at 262,144 cells = 64 KiB at 2-bit:

| samples/cell | logistic regression | LUT | delta |
|---:|---:|---:|---:|
| 0.04 | 0.688 | 0.539 | **−0.149** |
| 0.38 | 0.684 | 0.603 | **−0.081** |
| 1.14 | 0.683 | 0.694 | +0.010 |
| 11.44 | 0.684 | **0.818** | +0.133 |

**Below ~1 sample per cell the LUT loses to a 4-parameter linear model.** Above ~4 it wins,
because a table can express nonlinearity a linear model cannot. At 262,144 cells that means
**~2.6 million labelled rows** to be safe.

The LUT is cheap at inference and expensive at collection. `bench/sample_wall.py`

---

## What does not work

- **A LUT cannot accelerate a proof-of-work hash.** Tabling an n-bit→n-bit function needs 2^n
  entries. Break-even is 2–4 dependent ALU ops in L2 and never in DRAM; keccak's chi is 2 ops.
- **Per-coin LUT kernels.** The 3.79× needs M≥16 thresholds per row. A single chain has M=1,
  where this kernel measured **0.16×** — six times slower than direct compare.
- **SMEM for random lookup.** 5× slower, above.
- **Packing below 32 bytes.** Invisible, above.
- **Optimising arithmetic above 24 MiB of working set.** Copy vs decision measured **1.00×**.

---

## Validation before accuracy

`bench/validate_model.py` — fits the decision model and checks the tripwire:

```
well-specified data     fitted=True  converged=True   max|w|=  7.32   acc=0.8274  ok
quasi-separable data    fitted=True  converged=False  max|w|=191.11   acc=0.9998  DIVERGED
```

**99.98% accuracy with garbage coefficients.** `fitted=True` is not evidence; `converged` and
`max_abs_weight` are. Any accuracy claim without them is unfalsifiable.

## Measurement validity

A miner at 100% GPU utilisation was found mid-session and invalidated two benchmarks. `guard.py`
now refuses to run on a busy card:

```
python3 bench/guard.py assert-idle    # exit 1 if contended
python3 bench/guard.py watch <cmd>    # verify idle before AND after
```

Numbers marked *(contended)* were taken while the card was busy; their **ratios** hold (both
arms measured in the same run) but their **absolutes are inflated**. Clean numbers are noted
as clean.

---

## Reproduce

```
# GPU ladder + SMEM + ALU
nvcc -O3 -arch=sm_89 -o /tmp/l bench/latency_ladder.cu   && /tmp/l
nvcc -O3 -arch=sm_89 -o /tmp/g bench/gpu_smem_alu.cu     && /tmp/g
nvcc -O3 -arch=sm_89 -o /tmp/a bench/alu_throughput.cu   && /tmp/a

# CPU ladder (clean — a GPU miner cannot touch host caches)
gcc -O2 -o /tmp/c bench/cpu_ladder.c && /tmp/c

# the four laws
python3 bench/coretex_table_vs_work.py   # the two-cliff table sweep
nvcc -O3 -arch=sm_89 -o /tmp/q bench/gather_quantum.cu   && /tmp/q
nvcc -O3 -arch=sm_89 -o /tmp/b bench/boundary_cliff.cu   && /tmp/b

# kernel correctness + rate
nvcc -O3 -arch=sm_89 -o /tmp/v bench/verify_sha3.cu && /tmp/v
nvcc -O3 -arch=sm_89 -o /tmp/s bench/sha3_scalar.cu && /tmp/s

# the accuracy wall (numpy only, no GPU)
python3 bench/sample_wall.py

# screen any CUDA codebase for register spill, no build system needed
nvcc -O3 -arch=sm_89 -Xptxas -v -c <file>.cu -o /tmp/o.o
```

---

## Unverified / open

- ~~Kernel launch cost and fusion ratio~~ — **re-measured clean: 1.404 µs launch, 79.81× chain
  vs fused, 5.7× cliff at the 16→24 MB crossing.** See `notes/CLEAN_RERUN.md`.
- **phi-2 decode: 85.73 tok/s = 153 GB/s = 80% of DRAM peak.** Decode is at the memory wall;
  headroom is ~20%, not 8×. The contended figure (12.87) was 6.7× low and inverted the
  conclusion.
- **The ladder's GPU rows** are from one device at one clock state. The cliff *positions* are
  hardware-specific; the *law* should not be.
- **The accuracy wall** used synthetic data with a known nonlinear boundary. Real tasks may
  differ.
- **Strata spill audit** (922 kernels, 96.2% clean) is in `results/strata_spill.txt`; the
  conclusion that decode is dispatch-bound rests on a separate audit, not on this repo.

---

## Licence

Benchmarks and notes: MIT. Nothing here is derived from proprietary code.
