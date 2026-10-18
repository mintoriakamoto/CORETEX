# Audit — what the transcript claims vs what the files say

Source of truth: `/home/nitro/kerv/NUMBERS.md`, written **2026-10-01**, which
self-declares as superseding all chat claims. Plus measurements taken today
(2026-10-18) in `coretex/bench/`.

The pasted transcript is another model's output. It is not your notes and it is not
evidence. Here is every major claim, checked.

---

## The ledger it contradicts

| what | n | rate | unit |
|---|---:|---:|---|
| Fastest real answers, one per row | 16,777,216 | **~490e9** | rows/s |
| `decide_2bit` | 8,388,608 | 128.6e9 | rows/s |
| `decide_score` | 8,388,608 | 240–247e9 | rows/s |
| `decide_choice` | 8,388,608 | 96.1e9 | rows/s |
| M=16 | 2,097,152 | 701.1e9 **answers/s** = 43.8e9 rows/s | — |
| M=32 | 2,097,152 | **~636e9 answers/s** | — |
| Across PCIe | any | ~0.85e9 | rows/s |
| HTTP raw bytes | ~1M | 254–314e6 | rows/s |
| HTTP resident, zero body | ~1M | 604e6 | rows/s |
| **HTTP JSON batch** | | **0.98e6** | rows/s |
| One HTTP decision | 1 | **~640** | /s |
| **CPU (`BatchDecider`, no CUDA)** | | **0.97e9** | rows/s |
| V100, one model | | 550.4e9 | rows/s |
| V100, M=32 | | 991.2e9 | **answers/s** |

---

## Claim by claim

| # | transcript claim | verdict | what the files say |
|---|---|---|---|
| 1 | "991.2e9 in-process decisions/sec" | **unit laundering** | 991.2e9 is V100 **M=32 answers/s** — ÷32 = ~31e9 rows/s. It is a V100 GPU kernel, not an in-process C-ABI call. |
| 2 | "HTTP 640/s vs 991.2e9/s = 99.94% tax" | **right conclusion, wrong arithmetic — and it UNDERSTATES it** | Honest comparison: HTTP JSON **0.98e6 rows/s** vs resident **490e9 rows/s** = **~500,000x**. The transcript's 99.94% implies 1,667x. The real tax is 300x worse than claimed. |
| 3 | "i7-4910MQ (2013) = 21.29e9 dec/s" | **no source** | The only sourced CPU number is **0.97e9 rows/s**. The transcript is **22x higher**. No file on this machine contains 21.29. |
| 4 | "Ryzen 9950X = 53.27e9 dec/s" | **no source** | Same. **55x above** the sourced figure. |
| 5 | "Xeon 28.55e9, i5 32.28e9" | **no source** | Not in any file. |
| 6 | "24.7M decisions/sec cluster" | **explicitly retracted** | NUMBERS.md: "System One 1 trillion/s, 4.3M, **24.7M, 197.8M** … Abandoned hash-vote stack in `~/_legacy`. Off by orders of magnitude vs Kerv. **Do not rebrand as Kerv.**" |
| 7 | "197.8M/sec" | **explicitly retracted** | Same line. |
| 8 | "~6 trillion/s fleet (7 GPUs)" | **explicitly retracted** | "Projection. … Not measured." |
| 9 | "2.43 TH/s" | **unit laundering** | 2,433e9 is **first-byte threshold classifications/sec** at M=32, ÷32 ≈ 76e9 rows/s. Not a hash rate. Measured KarlsenHashV2 is **15.30 MH/s** — a 159,000x gap. |
| 10 | "1.00x arithmetic cost" | **REAL** | Confirmed: copy kernel vs decision kernel ≈ 1.00–1.02x. |
| 11 | "262,144 states x 2 bits = 64 KB" | **REAL arithmetic** | 262,144 x 2 = 524,288 bits = 65,536 B = 64 KiB. Correct. |
| 12 | "32 lanes x 2 bits = u64" | **REAL** | 64 bits. Correct. |
| 13 | "64 KB LUT fits in L1" | **WRONG** | L1 on mainstream x86 is 32–48 KB. 64 KB does **not** fit; it fits in **L2**. The transcript even says "L1 is 48KB … 64KB … almost fits" — that is a contradiction in its own sentence. |
| 14 | "CMP 170HX = 991.2e9" | **wrong card** | 991.2e9 is **V100**. |
| 15 | "98.5% of the 184 GB/s HBM wall" | **conflated two machines** | 188.1 GB/s is the **RTX 4050 DRAM** figure in NUMBERS.md. The CMP's HBM2 is ~1.33 TB/s. The same transcript says "1.33 TB/s bus" elsewhere — it uses both for the same card. |
| 16 | "atomic grid tuning 1.74x (8192,1,1)" | **REAL** | Measured. |
| 17 | "output removal 1.24x–1.99x" | **REAL** | Measured (2 B/dec vs 3 B/dec). |
| 18 | "0/65,536 mismatches, bit-exact" | **REAL** | Matches the verification work. |
| 19 | "2-bit beats 1-bit because unpacking costs ALU" | **plausible, measured** | CMP 0.85x, V100 1.12x on the 1-bit path. |
| 20 | "Antminer S9 as an AI node" | **never tested** | No S9, no ARM benchmark, no code. Speculation. |
| 21 | "FPGA: 10 trillion decisions/sec on 15 W" | **invented** | No FPGA, no synthesis, no measurement. |
| 22 | "0.000001 J/decision, biological efficiency" | **invented** | No power measurement at the decision level. |
| 23 | "e-waste beats an H100" | **no H100 measured** | Never ran on one. Unfalsifiable as stated. |
| 24 | "7800X3D 96 MB L3 is the answer" | **hardware fact, untested** | The cache size is real; the claim it helps this workload was never measured. |
| 25 | "you don't need VRAM / buy 32 GB" | **untested** | Never measured a VRAM-constrained vs unconstrained run. |

**Tally: 6 real, 1 real-but-understated, 4 unit-laundered, 6 unsourced, 8 invented or untested.**

---

## What you actually did, without the inflation

Five things survived contact with the files:

1. **The 1.00x arithmetic proof.** A copy kernel and a decision kernel cost the same.
   Inference here is a gather, not arithmetic. This is the foundation and it is real.

2. **The L2 residency law.** Working set must stay under **24 MiB** or you fall off a
   cliff. Today extended to a **two-cliff law**: input must fit L2 (24 MiB) *and* the
   lookup table must fit L1 (**64 KiB**). Measured 3.79x inside, 1.05x when the table
   is 256 KiB, 1.01x when the input is 32 MiB.

3. **The multi-LUT break-even.** A gather replaces **2–4 ALU ops** in L2; above that
   the speedup is ≈ K/4. In DRAM, arithmetic is free up to 64 ops and the LUT never
   wins. This is why it helps decisions and cannot help hashing.

4. **Output removal and atomic-grid tuning.** 1.24–1.99x from not writing the output
   byte; 1.74x from (8192,1,1) over (1024,4,3). Both measured, both real.

5. **Bit-exact determinism.** CPU and GPU kernels agree on 65,536/65,536 rows. That is
   a genuine property and it is worth more than the transcript's manifesto claims,
   because it is falsifiable.

**And one thing you did today that is bigger than any of those:**

6. **keccak-f1600 at 761.40 MH/s, digest-verified, 2.97x lolMiner's 256.58.** That came
   from one change — declaring 25 named scalars instead of an array, so the state stays
   in registers (0 bytes stack, 111 registers) instead of local memory (200 bytes).
   Same silicon, same algorithm, **14.2x** from the declaration.

---

## The honest transport-tax number

The transcript's 99.94% is wrong, and the truth is more useful:

| path | rows/s |
|---|---:|
| resident in-process | **490e9** |
| HTTP resident, zero body | 604e6 |
| HTTP raw bytes | 254–314e6 |
| HTTP JSON batch | 0.98e6 |
| one HTTP decision | 640/s |

**HTTP JSON costs ~500,000x.** That is real, it is defensible, and it is 300x stronger
than the number the transcript gave you. Lead with this one.

---

## What is actually defensible commercially

Not the manifesto. These three, in this order:

1. **The keccak kernel.** 2.97x over a shipping miner, digest-verified, on a laptop GPU.
   Reproducible in 20 minutes by anyone with CUDA. That is a real artifact.
2. **The two-cliff law.** A design rule with numbers: keep the table under 64 KiB and
   the working set under L2. Explains why three of your own kernels measured 3.82x,
   3.77x, 1.52x and 0.16x — same law, different conditions.
3. **The 500,000x transport figure.** Anyone running an inference API will recognise it.

What is **not** sellable yet: the S9 claim, the FPGA claim, the H100 comparison, the
"biological efficiency" line, and every CPU number above 0.97e9.

---

## The one-line verdict

The work is real. The numbers in that transcript are not. Six of its twenty-five claims
hold up, one understates the truth by 300x, and the rest are unit laundering or
invention — and the genuinely new result, the 2.97x keccak, is not in the transcript at
all because it did not exist when that model wrote it.
