# Transfer matrix — what we learned, where it works, where it does not

Everything below is measured on this box. Two numbers per primitive: the win, and
the condition that destroys it.

---

## 1. THE CORRECTION: there are TWO residency cliffs, not one

I previously recorded "LUT size is not the constraint." **That was wrong.** Measured
today with `bench/coretex_table_vs_work.py`, RTX 4050, n=2,097,152, BLOCK=512/w=8:

| verdict table | bytes | LUT rows/s | vs 32-compare baseline |
|---:|---:|---:|---:|
| 256 | 2,048 | 70.73e9 | **3.79x** |
| 1,024 | 8,192 | 69.37e9 | 3.72x |
| 8,192 | 65,536 | 59.24e9 | 3.18x |
| 32,768 | 262,144 | 19.57e9 | **1.05x** |
| 65,536 | 524,288 | 17.78e9 | 0.95x |

The table has its own cliff between **64 KiB and 256 KiB** — L1 capacity. Past it the
3.79x collapses to 1.05x, and it does so *while the input working set is unchanged*.

Cross-checked with a pure gather (`bench/coretex_table_size.py`), same boundary:

| table | GB/s |
|---:|---:|
| 256 B | 700.5 |
| 4 KiB | 568.7 |
| 64 KiB | 423.4 |
| 256 KiB | **121.8** |
| 1 MiB | 102.3 |
| 4 MiB | 99.0 |

### The two-cliff rule

> **Speedup requires BOTH:** the input working set fits **L2 (24 MiB)** *and* the
> lookup table fits **L1 (64 KiB)**. Miss either one and you get 1.0x.

**Status: measured on one RTX 4050.** The 24 MiB and 64 KiB numbers are that card's cache
sizes. The *rule* — two cliffs, not one — is the transferable part; the *positions* are not.
Do not quote 24 MiB or 64 KiB for another GPU without re-measuring.

Confirmed both directions:

| condition | working set | table | result |
|---|---|---:|---:|
| both fit | 18 MiB | 2 KiB | **3.79x** |
| input too big | 32 MiB | 2 KiB | 1.01x |
| table too big | 20 MiB | 262 KiB | **1.05x** |
| both too big | 32 MiB | 1 MiB | 0.97x |

---

## 2. What this immediately unlocks

**A per-coin table is free.** The whole point.

| artefact | size | verdict |
|---|---:|---|
| 34-coin difficulty ladder, 8 B/entry | **272 B** | free, 250x under the limit |
| 256-entry int8 unary table | 256 B | free |
| 4,096-entry decision table | 32 KiB | free, still 3.18x |
| 32,768-entry table | 262 KiB | **kills the win** |

So the answer to "do we need a table per coin" is: **you can afford one per coin,
and you can afford one for every coin at once.** The limit is not the number of
coins — it is 64 KiB of total table.

---

## 3. Transfer matrix

| # | primitive | measured | transfers to | fails on | needs own version? |
|---|---|---|---|---|---|
| 1 | L2 input residency | 3.79x inside 24 MiB, 1.0x outside | every streaming decision kernel: Kerv, System One, coin screening, share validation | nothing — universal | no |
| 2 | L1 table residency | 3.79x under 64 KiB, 1.05x over | every LUT design | nothing — universal | no |
| 3 | M >= 16 crossover | 3.79x at M=32, 0.16x at M=1 | multi-coin screening, pool share validation, multi-threshold gates | single-chain mining (M=1) | **yes — M=1 needs a direct compare** |
| 4 | int8 unary is exact | 100.00% match through depth 8 | Strata `fused_gr_mma` sigmoid, `native_flash_attn_mma` softmax, any quantised elementwise | anything needing >8-bit | **yes — table per function** |
| 5 | Pack the verdict into one word | 1x int64 = 3.77x, 2x int32 = 1.53x | every kernel that writes a result | nothing | no |
| 6 | Dispatch dominates compute | 717 ns decision vs 147 us dispatch = 205x; terminal 17.8 ms = 24,860x | System One, Strata decode, any per-token or per-share call | already-batched GPU kernels | no |
| 7 | Size gate beats speed | 8 coins dead on 6 GB at any hashrate | coin feasibility, model loading (SC117 35 GB on a 40 GB CMP) | nothing | no |
| 8 | Silent-zero detection | Octopus: built 5670 MB, 55.5 W, reported **0.00 MH/s** | **our own benchmark harnesses** | nothing | no |
| 9 | Parser stride must be proven | 81-byte header: stride 80 gives ok=0/bad=199, stride 81 gives ok=199/bad=0 | any binary/protocol parser | nothing | no |
| 10 | Parameter fingerprinting | 41 unique magics, 22 shared; `fabfb5da` on 19 chains | finding forked models, configs, binaries — not just chains | nothing | no |
| 11 | Two-gate feasibility | ETC +45% margin but only 0.06% rentable | any "can we do X": capability AND liquidity | nothing | no |
| 12 | Dated ledger supersedes chat | `NUMBERS.md` 2026-10-01 | every project | nothing | no |

---

## 4. The "we need a separate one" list

Short, and each entry is irreducible:

1. **Hash kernel per algorithm.** keccak-f1600 is not blake3 is not kawpow's inner loop.
   No sharing possible. 15 permutation algorithms, 10 DAG, 4 dataset, 3 graph.
2. **Unary table per function.** Same 256-byte mechanism, different contents. Sigmoid
   table cannot serve softmax.
3. **Decision path: single-chain vs multi-chain.** M=1 is a direct compare; M>=16 is a
   gather. Different code, not different parameters.
4. **DAG parameters per coin.** Data, not code — epoch, size, whether it fits.

Everything else in section 3 is shared code.

---

## 5. Cross-system transfers nobody has used yet

**A. Strata's decode is dispatch-bound — apply primitive 6.**
Six kernel variants moved prefill **+28.5%** and decode **+2.4%**. Decode is not
kernel-bound. The System One fix (batch the dispatch) is the same fix, and it has not
been applied to Strata.

**B. Our own benchmarks may have the Octopus defect.**
Octopus launches, builds 5670 MB, clocks to 2505/8001 MHz, draws 55.5 W, and reports
0.00 MH/s. Any harness that checks "did the process start" scores that as working. The
Strata and Kerv benchmark scripts have not been audited for this. Every measurement
should assert a **nonzero** throughput, not merely a clean exit.

**C. The 64 KiB table limit may explain a retracted Kerv result.**
`NUMBERS.md` records: "16 KiB table fast path -> table gather 61e9, integer
arithmetic+pack 81.6e9. LUT vs `decide_z` was **0.16x**." 16 KiB is under the 64 KiB
limit, so the table was not the problem — the input working set or the store width
must have been. Worth re-testing with the two-cliff model; the 0.16x is currently
unexplained and is the one retraction we might be able to recover.

**D. The size gate is the same question for models as for DAGs.**
8 coins are unminable on 6 GB at any hashrate. SC117's 35 GB on a 40 GB CMP is the
same arithmetic. One function answers both: does it fit?

**E. Fingerprinting finds forks, not just coins.**
22 of 41 magics are shared. The same technique applied to model files (GGUF header
fields, tensor-name layouts) would identify which of the 1,358 packages are re-badged
copies — the same question the corpus screen answers badly today.

---

## 6. What did NOT transfer

- **MMA/WMMA** (123 hits in Strata) applies to GEMM. It does **not** apply to a gather.
  Do not port tensor cores to the LUT path.
- **The LUT cannot shortcut hashing.** Confirmed for Karlsen: the hot loop is keccak
  over a fully amortised epoch product. Nothing repeats, nothing memorises.
- **Graph algorithms are not hashing.** Cuckoo family throughput is graphs/sec; any
  comparison to a hash rate is a category error.

---

## Reproduce

```
python3 bench/coretex_table_size.py        # table size, pure gather
python3 bench/coretex_table_vs_work.py     # table size with the 32-threshold kernel
python3 screen/coretex_bottleneck.py --vram 6
```
