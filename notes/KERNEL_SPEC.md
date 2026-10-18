# Per-coin kernel spec

**A per-coin LUT kernel does not exist as a useful thing.** The measured 3.77x needs
M >= 16 thresholds per row. A single chain has M = 1, where this exact kernel measured
**0.16x — six times slower than the direct compare it replaced.** Per coin, the LUT is
a loss.

So "our own kernel for each coin" resolves to three separate things, and only one of
them is per-coin:

| layer | granularity | LUT? |
|---|---|---|
| hash kernel | per **algorithm** — it is the math | never |
| DAG plan | per **coin** — epoch, size, fits or not | never |
| decision path | shared across coins, M >= 16 only | yes, but not per coin |

---

## The 27 algorithms, grouped by what the kernel actually does

### 1. Single-permutation hashes — compute-bound, no table possible

Karlsenhashv2, SHA3x, FishHash, NexaPow, BeamHashIII, Blake3DCR, HeavyHash-Pyrin,
SHA256-GRAM, Blake3-Alephium, Sha512/256D, Xelishashv3, Abelhash, Pearl, Qhash, QPoW,
DynexSolve

Per nonce the work is a fixed permutation (or a short chain of them). Nothing is
memorised, nothing repeats, so no lookup table can replace it. Measured proof: the
Karlsen hot loop is `keccak256(header[0..71] || packed || le64(nonce))` and the 8x8
epoch matmul is amortised to zero in `prepare_epoch_product_kernel` once per job.

**Kernel work:** unroll the round function, hold state in registers, minimise register
pressure to keep occupancy, batch nonces to hide latency. Compiler/asm work, not
algorithmic.

### 2. DAG-based — memory-bound, the epoch is the whole problem

Ethash, Etchash, KawPow, ProgPow, ProgPowZ, EvrProgPow, FiroPow, MeowPow, EthashB3,
Ubqhash

~64 pseudo-random reads from a multi-GiB DAG per nonce. Compute is trivial; the kernel
waits on memory. Confirmed by measurement: KawPow runs at **0.193 Mh/s/W** against
FishHash at **0.66** and NexaPow at **0.89** — the DAG families are 3-5x less efficient
per watt because they are waiting.

**Kernel work:** DAG residency and access pattern. Keep the epoch in VRAM and never
re-read it from host. The hard gate is size — `1 GiB + epoch x 8 MiB`:

| coin | epoch | DAG | 6 GB (4.89 GiB usable) |
|---|---:|---:|---|
| EPIC | 501 | 4.91 GiB | fails by 2% |
| ZANO | 515 | 5.02 GiB | fails by 3% |
| RVN | 611 | 5.77 GiB | fails |
| OCTA | 1409 | 12.01 GiB | fails |
| QUAI | 1424 | 12.12 GiB | fails |
| QKC | 3206 | 26.05 GiB | fails |
| ETHW | 3371 | 27.34 GiB | fails |
| ETC | 3408 | 27.62 GiB | fails |

### 3. Dataset / scratchpad — cache-resident, size-bound

Autolykos (2 GiB table), Octopus (5.7 GiB dataset), Verthash (dataset),
CryptoNightGPU (2 MiB scratchpad per thread)

Both measured failure modes on 6 GB are recorded and are *different*:

- **Autolykos** — `error in allocating memory 0`. Never starts.
- **Octopus** — builds 5670 MB in 8069 ms, clocks to 2505/8001 MHz at 55.5 W, then
  reports **0.00 MH/s**. Starts, runs, produces nothing.

The second is the dangerous one: any harness that checks "did the miner launch" will
score it as working.

### 4. Graph search — not hashing at all

CuckooCycle, Cuckaroo29, Cuckatoo32

These solve a graph problem (find cycles in a large bipartite graph), so throughput is
in **graphs/sec**, not hashes/sec. Never compare them to a hash rate. All need 11+ GiB
here and cannot run.

---

## Where the LUT does belong

One place, and it is not per coin: **simultaneous screening against many thresholds.**
At M=32 one u64 gather replaces 32 compares for 3.77x, provided the working set stays
under L2 (24 MiB on this card). That is a *pool-side* or *multi-chain-router* shape, not
a miner shape.

The five KawPow chains (KRGN, NEOX, XNA, QUAI, RVN) share an algorithm, so one hash
could be checked against all five targets at once — but that is M=5, still below the
M>=16 where the LUT starts winning. It would lose.

---

## Per-coin command

```
python3 screen/coretex_profile.py --vram 6        # every coin, with its kernel spec
python3 screen/coretex_feasibility.py --vram 6    # minable set + rig counts
```

`coretex_profile.py` prints, per coin: runnable / unmeasured / dead, the measured
hashrate, the bottleneck class, what the kernel work is, and the decision path.

Source of truth for older Kerv figures: `/home/nitro/kerv/NUMBERS.md` (2026-10-01).
