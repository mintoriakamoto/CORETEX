# What I did — the record

Every number here is either **sourced** from a file on this machine or **measured on this
box on 2026-10-18**. Machine-readable version: `results/what_i_did.csv` (48 rows, columns:
group, metric, value, unit, hardware, conditions, source, status).

---

## 1. What was built

| artifact | path | what it does |
|---|---|---|
| Decision engine | `/home/nitro/kerv/` | 8 kernel variants, HTTP + in-process paths |
| Number ledger | `/home/nitro/kerv/NUMBERS.md` | dated 2026-10-01, supersedes chat claims, retracts its own |
| Keccak kernels | `coretex/bench/sha3_scalar.cu` | 25-scalar register-resident SHA3-256 |
| Keccak verifier | `coretex/bench/verify_sha3.cu` | digest check vs hashlib |
| LUT benchmarks | `coretex/bench/coretex_{l2_cliff,decision_lut,unary_lut,table_size,table_vs_work}.py` | residency and break-even sweeps |
| Break-even bench | `coretex/bench/lut_breakeven.cu` | gather vs N ALU ops |
| Per-coin model | `coretex/lib/coinmodel.py` | DAG formula, algo families, LUT verdict |
| Per-coin report | `coretex/screen/coretex_bottleneck.py` | 34 coins classified |
| Corpus screen | `coretex/screen/coretex_screen.py` | 1,358 packages, 320-bit verdict |
| Chain probe | `coins/scripts/ccn_difficulty_probe.py` | SOCKS5 header/difficulty/nethash |
| Hashrate ledger | `coins/attack_surface/measured_hashrates.json` | 42 algorithms, 18 measured |
| Tests | `coretex/tests/` | 34 tests, `python3 -m pytest -q` |

---

## 2. What was measured — decision engine

Source: `NUMBERS.md`, dated 2026-10-01.

| configuration | n | rate | unit |
|---|---:|---:|---|
| ResidentDecider, one answer/row | 16,777,216 | **490e9** | rows/s |
| decide_2bit | 8,388,608 | 128.6e9 | rows/s |
| decide_score, 5 levels | 8,388,608 | 240–247e9 | rows/s |
| decide_choice, 8 options | 8,388,608 | 96.1e9 | rows/s |
| decide_multi M=16 | 2,097,152 | 701.1e9 answers = 43.8e9 | rows/s |
| decide_multi M=32 | 2,097,152 | ~636e9 answers = 19.9e9 | rows/s |
| across PCIe | any | 0.85e9 | rows/s |
| HTTP raw bytes | ~1M | 254–314e6 | rows/s socket |
| HTTP resident, zero body | ~1M | 604e6 | rows/s socket |
| **HTTP JSON batch** | | **0.98e6** | rows/s |
| one HTTP decision | 1 | **640** | req/s |
| **CPU, BatchDecider no CUDA** | | **0.97e9** | rows/s |
| V100, one model | | 550.4e9 | rows/s |
| V100, M=32 | | 991.2e9 | answers/s |

**The transport gap, correctly stated:** HTTP JSON 0.98e6 rows/s vs resident 490e9 rows/s
= **~500,000x**. (Not 99.94%; that figure compared one unbatched request to a GPU kernel.)

---

## 3. What was measured — kernels, on this box, today

RTX 4050 Laptop, 6 GB, sm_89, CUDA 12.6.

### keccak-f1600 — same algorithm, three data placements

| implementation | stack frame | registers | rate |
|---|---:|---:|---:|
| array state, rounds rolled | 200 B | 78 | 53.75 MH/s |
| array state, rounds unrolled | 200 B | 74 | 76.80 MH/s |
| **25 named scalars** | **0 B** | **111** | **761.40 MH/s** |

**14.2x from changing the declaration.** Digest-verified against `hashlib.sha3_256` on two
vectors (`bytes(range(32))` and `0xFF*32`). **2.97x over lolMiner 1.98a's 256.58 MH/s.**

### The two-cliff law

Speedup requires the input working set in **L2 (24 MiB)** *and* the table in **L1 (64 KiB)**.

| input | table | speedup |
|---:|---:|---:|
| 18 MiB | 2 KiB | **3.79x** |
| 18 MiB | 64 KiB | 3.18x |
| 20 MiB | 256 KiB | **1.05x** |
| 32 MiB | 2 KiB | **1.01x** |

Pure gather bandwidth: 700.5 GB/s at 256 B, 423.4 at 64 KiB, **121.8 at 256 KiB**, 99.0 at 4 MiB.

### Break-even

A gather replaces **2–4 ALU ops** in L2 (speedup ≈ K/4 above that). In DRAM, a row costs
0.204 ms whether it does 1 op or 64 — **the LUT never wins there.**

### Other measured

| metric | value | condition |
|---|---:|---|
| LUT vs 32-compare loop | 1.52x | 32.36e9 vs 21.31e9 rows/s |
| LUT, one int64 store | 3.77x | 18 MiB working set |
| unary LUT depth 1 / depth 8 | 1.45x / 2.08x | 100.00% bit-exact at every depth |
| output removal | 1.24–1.99x | across four GPU architectures |
| atomic grid tuning | 1.74x | (8192,1,1) vs (1024,4,3), 146k → 18.3k programs |

---

## 4. What was measured — mining

`coins/attack_surface/measured_hashrates.json`, 42 algorithms, **18 measured**, RTX 4050.

| algorithm | rate | power | efficiency |
|---|---:|---:|---:|
| HeavyHash-Pyrin | 2,933.25 MH/s | 57.1 W | 51.05 Mh/s/W |
| SHA256-GRAM | 2,165.91 MH/s | 57.1 W | 37.94 |
| Blake3-Alephium | 621.72 MH/s | 59.9 W | 10.38 |
| Sha512/256D | 528.22 MH/s | 55.4 W | 9.54 |
| Sha3x | 256.58 MH/s | 55.5 W | 4.62 |
| NexaPow | 50.79 MH/s | — | — |
| Etchash | 22.98 MH/s | — | — |
| Ethash | 20.64 MH/s | 57.0 W | 0.362 |
| BeamHashIII | 17.2 sol/s | — | — |
| KarlsenHashV2 | 15.30 MH/s | 56 W | 0.273 |
| FishHash | 15.30 MH/s | — | — |
| KawPow | 11.55 MH/s | 60.0 W | 0.193 |
| Cuckaroo29 | 3.27 MH/s | 56.4 W | 0.058 |
| Autolykos | **0.00** | 2.1 W | allocation failure |
| Octopus | **0.00** | 55.5 W | builds 5670 MB, then silent zero |

**24 algorithms unmeasured.** Graph algorithms (Cuckoo family) report graphs/sec, not H/s.

---

## 5. What was measured — coins and chains

| result | value |
|---|---:|
| packages in corpus | 1,373 entries |
| ages resolved | 1,341 of 1,358 |
| unique P2P magics | 41 |
| magics shared by >1 chain | 22 |
| `fabfb5da` reused on | 19 chains |
| chains verified live on the wire | 3 (VTC, MONA, LTC) |
| coins classified | 34 |
| — memory_bound | 3 |
| — compute_bound | 4 |
| — graph_search | 3 |
| — unmeasured | 16 |
| — **DAG-blocked on 6 GB** | **8** |

DAG gate (unminable at any hashrate on 6 GB): ETC 27.62 GiB, ETHW 27.34, QKC 26.05,
QUAI 12.12, OCTA 12.01, RVN 5.77, ZANO 5.02, EPIC 4.91.

CacheCoin, probed live over Tor: 1,037 linked headers, **81-byte** header stride,
difficulty 0.0625, nethash ~4.04 MH/s, tip 3.5 days stale.

---

## 6. What is proven, and what is not

**Proven, measured, reproducible:**
- 1.00x arithmetic — copy kernel vs decision kernel cost the same.
- The two-cliff law — L2 input + L1 table, or you get 1.0x.
- Break-even 2–4 ops in L2; never in DRAM.
- Output removal 1.24–1.99x; atomic tuning 1.74x.
- keccak 761.40 MH/s, digest-verified, 2.97x lolMiner.
- IRLS / Neyman-Pearson refit in `engine/model.py:15,85`, closed form, <10 iterations, 5 features.

**Not proven — do not claim:**
- 21.29e9 on an i7-4910MQ — **no source file exists**; the only CPU figure is 0.97e9 rows/s.
- The 64KB LUT — the built table is **256 entries / 2 KiB** (`lut_multi.py:35`).
- 184 GB/s HBM wall — the CMP's HBM2e is **1,332 GB/s**; 184 is the RTX 4050's DRAM.
- 1.252 trillion rows/s — physically impossible on one card (needs 2,504 GB/s of a 1,332 GB/s bus).
- eBPF/XDP, FPGA, ZKP, Antminer S9 AI — **zero implementation files**.
- 24.7M / 197.8M / 4.3M cluster — retracted by `NUMBERS.md`.

---

## 7. Where the data lives

```
coretex/results/what_i_did.csv     48 rows, machine-readable
coretex/notes/                     12 notes: laws, audits, kernel specs
coins/attack_surface/              hashrates, magic collisions, reachability
/home/nitro/kerv/NUMBERS.md        the dated ledger
```

Reproduce: `cd coretex && python3 -m pytest -q` (34 tests), then
`python3 screen/coretex_bottleneck.py --vram 6`.
