# CORETEX

**C**ache-**O**nly **R**esident **E**xact **T**able **EX**ecution

A measured study of table-driven screening kernels on consumer silicon, plus a
GPU mining-feasibility tool built on what the measurements turned up.

Every number here was produced on this machine and is reproducible from the
scripts in `bench/` and `screen/`. Nothing is projected. Where this README and
`/home/nitro/kerv/NUMBERS.md` disagree, that file wins.

Device for all GPU figures: **NVIDIA RTX 4050 Laptop, 6 GB, 24 MiB L2, idle.**

---

## The two laws

### 1. The L2 cliff

A table-driven kernel's speedup is a function of **L2 residency** — not table
size, not lane count, not compute replaced. Inside the cache: ~3.8x. Outside: 1.0x.

| tables | rows | working set | speedup |
|---:|---:|---:|---:|
| 1 | 2,097,152 | 18.0 MiB | **3.774x** |
| 4 | 262,144 | 9.0 MiB | 3.228x |
| 4 | 1,048,576 | 36.0 MiB | **0.997x** |

Full data, method and limitations: **`notes/L2_CLIFF.md`**.

This one law reconciles every contradictory figure this project produced —
3.82x, 3.774x, 1.52x, 0.995x, 1.00x were all the same measurement at different
working-set sizes.

### 2. Exactness

Once data is int8, every unary function has exactly 256 possible values. Storing
them is a **bijection, not an approximation**.

| chained sigmoids | expf | LUT | speedup | bit match |
|---:|---:|---:|---:|---:|
| 1 | 18.0 us | 12.5 us | 1.445x | 100.00% |
| 8 | 86.3 us | 41.4 us | **2.084x** | 100.00% |

The advantage grows with chain depth because `expf` is compute-bound and the
gather is bandwidth-bound.

---

## The tool: what can this GPU actually mine

Every mining calculator answers *"is this coin profitable"* assuming the
algorithm runs. None answer *"can this card run the algorithm at all"*.
Ethash-family epoch DAGs grow without bound — `1 GiB + epoch x 8 MiB` — so a
6 GB card silently cannot mine ETHW or ETC no matter what hashrate you quote.

```
python3 screen/coretex_feasibility.py --vram 6 12 24
python3 screen/coretex_feasibility.py --vram 6 --json
```

**6 GB — blocked by DAG (no hashrate fixes these):**

| coin | algo | epoch | DAG |
|---|---|---:|---:|
| ETC | Etchash | 3408 | 27.62 GiB |
| ETHW | Ethash | 3371 | 27.34 GiB |
| QKC | Ethash | 3206 | 26.05 GiB |
| QUAI | KawPow | 1424 | 12.12 GiB |
| OCTA | Ethash | 1409 | 12.01 GiB |
| RVN | KawPow | 611 | 5.77 GiB |
| ZANO | ProgPowZ | 515 | 5.02 GiB |
| EPIC | ProgPow | 501 | 4.91 GiB |

ZANO and EPIC miss by 2% against 4.89 GiB usable. At 24 GB all three of QUAI,
RVN and OCTA unlock.

**6 GB — minable, ranked by cost to reach 33% of network hashrate:**

| coin | algo | epoch | DAG | rigs 33% |
|---|---|---:|---:|---:|
| KRGN | KawPow | 22 | 1.17 GiB | **45.3** |
| KLS | Karlsenhashv2 | - | - | 190.2 |
| NEOX | KawPow | 307 | 3.40 GiB | 327.0 |
| XNA | KawPow | 242 | 2.89 GiB | 1,308.5 |
| IRON | FishHash | - | - | 5,264.7 |
| NEXA | NexaPow | - | - | 16,584.4 |

These are live `--vram 6` output and move with network hashrate. KLS reads 190.2 here
against 162.7 in `results/final_scores.json` — same formula, different nethash
snapshot. Quote the CLI, not the JSON, when they disagree.

---

## The economics inversion

Attackability and revenue are inversely correlated. KRGN is the cheapest chain in
a 1,358-package corpus to reach 33% on — **45 GPUs** — and the entire chain pays
**$0.91/day**.

Every chain cheap enough to take is a chain nobody uses. That is a
market-structure result, not a tool artefact.

---

## Measurement coverage

| | count |
|---|---:|
| Algorithms in the hashrate ledger | 42 |
| Measured | **18** |
| Coins scorable (hashrate + nethash + DAG fits) | **9** |

Newly measured this cycle: KawPow **11.55 MH/s @ 60.0 W** (SRBMiner 3.7.6,
Neurai epoch 242), plus Aleph 621.72, Radiant 528.22, Sha3x 256.58, GRAM 2165.91,
Pyrin 2933.25, PyrinV2 2846.13, Ethash 20.64, Ubqhash 20.64, EthashB3 11.19,
ZelHash 37.60, Cuckaroo29 3.27, Equihash144/5-EXCC 45.90.

**Not measured:** Abelhash, BeamHashIII (sol/s), Blake3DCR, CryptoNightGPU,
Cuckatoo32, CuckooCycle, DynexSolve, EvrProgPow, FiroPow, MeowPow, Pearl, QPoW,
Qhash, Verthash, Xelishashv3.

**Confirmed impossible on 6 GB** (retested on an idle GPU to rule out contention):

- **Autolykos** — `error in allocating memory 0`; clocks never leave 210/405 MHz, 2.1 W.
- **Octopus** — builds a 5670 MB dataset in 8069 ms, clocks up to 2505/8001 MHz at
  55.5 W, then reports **0.00 MH/s**. A silent failure at the VRAM edge: it looks
  like a working configuration in any report that only checks "did it start".

---

## The negative result

CORETEX does **not** accelerate proof-of-work. KarlsenHashV2's per-nonce loop is
`keccak256(header[0..71] || packed || le64(nonce))`; the 8x8 epoch matmul is
amortised to zero in `prepare_epoch_product_kernel` once per job. There is no
table opportunity in the hot path. Measured hashrate: **15.30 MH/s**, no LUT
figure is quoted because none exists.

It also cannot predict. A LUT is `u8 -> u64`; it has no gradient, no update rule,
no generalisation. The one genuine foresight available in this domain is
deterministic difficulty retarget, which is arithmetic, not inference.

---

## Layout

```
notes/L2_CLIFF.md                   the governing law, method and limits
notes/KERNEL_SPEC.md                per-algorithm kernel map; why per-coin LUTs lose
notes/TRANSFERABLE.md               Strata + System One + LUT: what actually moved the numbers
notes/TRANSFER_MATRIX.md            the TWO-cliff law + what ports where, and what does not
bench/coretex_l2_cliff.py           the sweep
bench/coretex_decision_lut.py       packed-store variant, 1.53x
bench/coretex_unary_lut.py          exactness, 1.45-2.08x
bench/hashrate_sweep.sh             lolMiner sweep (pty + ANSI stripping)
bench/bench_srb_pool.sh             SRBMiner against a live pool
bench/stratum_stub.py               handshake works; job format rejected
screen/coretex_feasibility.py       THE TOOL: --vram, --json
screen/coretex_profile.py           per-coin kernel spec (runnable/dead/bottleneck)
screen/coretex_bottleneck.py        reverse-engineered bottleneck class, all 34 coins
lib/coinmodel.py                    shared model: DAG formula, algo families, LUT verdict
tests/                              34 tests; `python3 -m pytest -q`
screen/coretex_score.py             DAG-gated scoring
screen/coretex_screen.py            320-bit corpus screen
screen/coretex_nethash_join.py      WhatToMine join (keys by tag, not name)
results/final_scores.json           minable vs DAG-blocked
results/feasibility_6gb.json        tool output
screen/corpus_verdicts.csv          all 1,358 packages ranked
```

## Known defects

- `eclipse_score` is derived from seed count and chain age, so the corpus screen's
  inverted axes double-count them. The axes are not independent.
- DAG epoch uses `height / 7500` for every ethash-family chain. Correct for
  KawPow/Ethash/Etchash here; other chains may differ.
- `stratum_stub.py` completes the handshake but SRBMiner rejects the synthetic job
  with `PARSE error: Abnormal hash length`. Pool benchmarking is the workaround.
