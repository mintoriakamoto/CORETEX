# What is on this PC, and what each thing is actually for

Inventory measured 2026-10-18. No projections.

---

## 1. An algorithm library — the most valuable thing here

`/home/nitro/coins/corpus` contains **233 hash-implementation source files** in portable C,
covering 20+ PoW families. This is not a scraped list of names; it is working reference
code with build context.

| family | source present | files |
|---|---|---|
| **X11 (all 11 components)** | `DASH(2014)/.../src/crypto/x11/` | blake, bmw, cubehash, echo, groestl, jh, keccak, luffa, shavite, simd, skein |
| Lyra2 / Lyra2RE / Lyra2Z | `SORA_SorachanCoin`, `GXX_GravityCoin` | `Lyra2.c`, `Lyra2RE.c`, `Lyra2Z.c` |
| scrypt (+ SSE2) | `EMD_Emerald`, `NAH_Strayacoin` | `scrypt.c`, `scrypt-sse2.cpp` |
| BLAKE2b | `NXC_Noxcoin`, RandomX trees | `blake2b.c` |
| keccak / SHA3 | throughout | 1,196 mentions |
| Argon2 | yes | 254 mentions |
| RandomX | 4 trees | 2,175 mentions |
| Equihash | yes | 162 mentions |
| Cryptonight | yes | 87 mentions |

Plus hand-optimized **SSSE3, NEON and ARM** variants of the X11 set already written by
other people — `ssse3/`, `arm_neon/`, `arm_crypto/` directories in the DASH tree.

**What it is for:** every remaining algorithm can be ported to CUDA and measured without
downloading anything. The reference implementation is already on disk.

---

## 2. X11 is the highest-value untested target — 11 wins in one algorithm

X11 is **eleven permutations chained in sequence**: blake, bmw, groestl, jh, keccak,
skein, luffa, cubehash, shavite, simd, echo. Every one is a register-residency candidate,
and the technique already measured **2.97x on keccak** — which is *one of the eleven*.

That means the same change applies eleven times inside a single algorithm. It is the
largest single opportunity visible from this box, it is used by a live chain (DASH,
6,716 source mentions), and the source for all eleven components is sitting in one
directory.

Untested. Not claimed. The next thing worth building.

---

## 3. Three verified CUDA kernels

| kernel | rate | vs lolMiner | verified |
|---|---:|---:|---|
| `bench/sha3_scalar.cu` | 761.40 MH/s | 2.97x | hashlib, 2 vectors |
| `bench/sha256_scalar.cu` | 2236.57 MH/s | 1.033x | hashlib |
| `bench/blake3_scalar.cu` | 3064.94 MH/s | 4.93x (compression-level) | official vector |

All three: **0 bytes stack frame**. The sha256 result (1.033x) is the control — it proves
the method returns ~1.0x when the baseline is already optimal, so the 2.97x and 4.93x are
real headroom, not measurement noise.

---

## 4. Two measured laws that apply beyond mining

**The two-cliff law.** Speedup requires the input working set inside **L2 (24 MiB)** *and*
the lookup table inside **L1 (64 KiB)**. Miss either and you get 1.0x.

| input | table | result |
|---:|---:|---:|
| 18 MiB | 2 KiB | 3.79x |
| 18 MiB | 64 KiB | 3.18x |
| 20 MiB | 256 KiB | 1.05x |
| 32 MiB | 2 KiB | 1.01x |

**The break-even law.** A gather replaces **2–4 ALU ops** in L2; above that, speedup ≈ K/4.
In DRAM, a row costs 0.204 ms whether it does 1 op or 64 — the table never wins there.

Together these explain every contradictory number the project produced (3.82x, 3.77x,
1.52x, 0.995x, 0.16x, 1.00x). They are general: they govern any cache-resident lookup.

---

## 5. Network identity for 1,358 chains

| asset | count |
|---|---:|
| packages | 1,449 directories |
| archives | 761 |
| `chainparams.cpp` | 47 |
| `chainparamsseeds.h` | 38 |
| unique P2P magics | 41 |
| magics shared by >1 chain | 22 |
| chains verified live on the wire | 3 |

**What it is for:** chain identification without trusting a website. The magic is the
honest fingerprint — a fork keeps the parent's magic, which is why `fabfb5da` appears on
19 chains and `fcc1b7dc` on 12.

---

## 6. The decision engine

`/home/nitro/kerv` — 195,885 lines, 763 files. Measured 490e9 rows/s resident,
0.98e6 rows/s over HTTP JSON. **~500,000x transport gap**, which is the single largest
measured inefficiency on this machine and has nothing to do with kernels.

---

## 7. What is *not* valuable here

- **241 GB of corpus is mostly bulk, not signal.** 761 archives and 781 ELF binaries
  dominate the bytes; the value is the ~233 source files and 47 chainparams.
- **The 16 unmeasured coins** have no hashrate data — nothing can be said about them.
- **8 coins are DAG-blocked on 6 GB** at any hashrate: ETC 27.62 GiB, ETHW 27.34,
  QKC 26.05, QUAI 12.12, OCTA 12.01, RVN 5.77, ZANO 5.02, EPIC 4.91.
- **Four of eight algorithm families cannot use the register technique at all** — scrypt
  (memory-hard), Ethash/KawPow (DRAM DAG), Cuckoo (graph search), Equihash (sort-bound).

---

## 8. The map: asset → use

| asset | who can use it | for what |
|---|---|---|
| 233 algorithm source files | anyone porting to GPU | reference for every PoW family, no download |
| X11 complete set | DASH-lineage miners | 11 register-residency candidates in one algorithm |
| 3 verified kernels | miner developers | drop-in faster keccak / blake3 |
| two-cliff + break-even laws | anyone with a lookup table | predicts speedup before writing code |
| 41 magics / 47 chainparams | chain analysts | identify forks and clones without a website |
| measurement ledger (54 rows) | anyone auditing claims | every number carries its source |
| kerv decision engine | agent/inference systems | 500,000x transport headroom |

---

## The one line

The unique asset is not the 241 GB. It is **233 algorithm implementations plus three
verified CUDA kernels plus two measured laws**, on one disk, with every number traceable
to a file. The next win is X11: eleven permutations, one already measured at 2.97x.
