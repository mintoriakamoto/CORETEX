# Per-algorithm optimisation — what to build for each, measured

No Kerv code is involved. Everything here is built in `coretex/bench/` against the
algorithm's own hot loop.

---

## The keccak family (KarlsenHashV2, SHA3x)

Three numbers, all measured on this box today:

| implementation | rate | note |
|---|---:|---|
| bare keccak-f1600 permutation, persistent state | **640.95 Mperm/s** | the ceiling |
| full SHA3-256, fresh state, rounds unrolled | **76.80 MH/s** | my kernel |
| full SHA3-256, fresh state, rounds rolled | 53.75 MH/s | my kernel, worse |
| lolMiner 1.98a, Sha3x | **256.58 MH/s** | the incumbent |

**lolMiner beats my kernel by 3.3x.** It does not beat the permutation ceiling — it
sits at 40% of it, which means there is still 2.5x of theoretical headroom, but I have
not captured it.

### Why my kernel loses: the state goes to local memory

`nvcc -Xptxas -v` reports **200 bytes of stack frame** on every fresh-state variant.
That is exactly 25 lanes x 8 bytes — the whole keccak state living in local memory
instead of registers. The persistent-state version reports **0 bytes** and runs 8x
faster.

| variant | stack | registers | rate |
|---|---:|---:|---:|
| persistent state | **0 B** | 72 | 640.95 Mperm/s |
| fresh state, rolled | 200 B | 78 | 53.75 MH/s |
| fresh state, unrolled | 200 B | 74 | 76.80 MH/s |

### The optimisation that applies, and it is not a lookup table

**Register residency of the 25-lane state.** A keccak state is 200 bytes; a thread has
255 registers = 2040 bytes, so it fits — but nvcc will not promote it while the state
is re-initialised per iteration. The known fix is **split-state**: 5 threads per
permutation, each holding 5 lanes (10 registers), using warp shuffles for theta and
chi. That is how high-performance keccak is written, and it is the only route from
76.8 to the 641 ceiling.

**A LUT cannot help.** Nothing in keccak repeats; every round is a fresh permutation of
the state.

---

## Per-coin recommendation

| coin | algo | family | hot loop | the optimisation that applies | can we beat the miner? |
|---|---|---|---|---|---|
| KLS | KarlsenHashV2 | keccak + matmul | keccak over amortised epoch product | register residency of the state; the matmul is already amortised to zero | **no** — lolMiner 15.30 MH/s |
| XTM | SHA3x | keccak | keccak-f1600 | split-state (5 lanes/thread) | **not yet** — 76.8 vs 256.58 |
| IRON | FishHash | permutation | fixed permutation | register residency, unroll | unmeasured |
| NEXA | NexaPow | scrypt-family | memory-hard, 2 MiB/hash | scratchpad residency; **not** compute | unmeasured |
| KRGN | KawPow | DAG | ~64 DAG reads/nonce | epoch residency, prefetch, coalescing | unmeasured vs 11.55 MH/s |
| NEOX | KawPow | DAG | same | same | same |
| XNA | KawPow | DAG | same | same | same |
| BEAM | BeamHashIII | Equihash | solver + GPU sort | sort throughput, not hashing | unmeasured |
| GRIN/AE/XTM | Cuckatoo/Cuckaroo | graph | cycle search | graph traversal | **cannot run** (11+ GiB) |
| 8 coins | Ethash/ProgPow/Etchash | DAG | same | **none — DAG does not fit** | **no, at any hashrate** |

---

## The rules that came out of this

1. **Register residency beats everything for permutation hashes.** 641 vs 76.8 on the
   same silicon, same algorithm, same card. The only variable was whether the state
   stayed in registers.

2. **`-Xptxas -v` is the first thing to run on any kernel.** A non-zero stack frame on
   a state-machine kernel means local memory. It is visible before you measure
   anything.

3. **A LUT is not the answer for any of these algorithms.** It applies only where a
   table replaces repeated arithmetic — decisions, unary functions, thresholds. It
   does not apply to a permutation, a DAG read, or a graph search.

4. **Where the DAG does not fit, no kernel helps.** 8 coins are dead on 6 GB
   regardless of implementation quality.

---

## What I would build next, per algorithm

| target | build | expected |
|---|---|---|
| SHA3x / Karlsen | split-state keccak, 5 threads/perm, warp shuffles | close the 76.8 -> 256 gap |
| KawPow (3 coins) | DAG-resident kernel with `cp.async` prefetch | beat 11.55 MH/s or prove it is memory-floor |
| NexaPow | scratchpad-resident scrypt | unknown until measured |
| Cuckoo family | nothing — does not fit in 6 GB | — |

---

## Reproduce

```
cd coretex/bench
/usr/local/cuda-12.6/bin/nvcc -O3 -arch=sm_89 -Xptxas -v -c sha3_bench.cu -o /tmp/s3.o   # shows 200 B stack
/usr/local/cuda-12.6/bin/nvcc -O3 -arch=sm_89 -o /tmp/s3 sha3_bench.cu && /tmp/s3         # 76.80 MH/s
/usr/local/cuda-12.6/bin/nvcc -O3 -arch=sm_89 -o /tmp/kb keccak_bench.cu && /tmp/kb       # 640.95 Mperm/s
```

CUDA toolkit is at `/usr/local/cuda-12.6/bin/nvcc` and is **not on PATH**. Earlier notes
claiming "no nvcc on nitro" were stale.
