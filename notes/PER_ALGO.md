# Per-algorithm optimisation — measured

No Kerv code involved. Everything here is built in `coretex/bench/` against the
algorithm's own hot loop, and every number is verified for correctness first.

---

## HEADLINE: keccak-f1600, 761 MH/s, 2.97x faster than lolMiner

| implementation | stack | regs | rate | verified? |
|---|---:|---:|---:|:--:|
| array state, rounds rolled | 200 B | 78 | 53.75 MH/s | yes |
| array state, rounds unrolled | 200 B | 74 | 76.80 MH/s | yes |
| **25 named scalars, unrolled** | **0 B** | **111** | **761.40 MH/s** | **yes** |
| lolMiner 1.98a, Sha3x | — | — | 256.58 MH/s | vendor |

**761.40 / 256.58 = 2.97x.** Median of 7 runs; the first run is a cold-clock outlier
at 617.37, the remaining six are 751–764.

Verified against `hashlib.sha3_256` on two vectors:

| input | expected | kernel |
|---|---|---|
| `bytes(range(32))` | `050a48733bd5c275…` | match |
| `0xff * 32` | `01ed9271b2e7bfdf…` | match |

### The only thing that changed was where the state lives

Same algorithm, same silicon, same card. `nvcc -Xptxas -v`:

| variant | stack frame |
|---|---:|
| array `uint64_t s[25]` | **200 bytes** — exactly 25 x 8, the state on the stack |
| 25 named `uint64_t` scalars | **0 bytes** |

A named scalar cannot be indexed, so nvcc has no addressable object to spill. The
array form is *addressable*, so ptxas puts it in local memory and every round does
25 local loads and stores.

**761.40 / 53.75 = 14.2x from a change of declaration style.** Not a better algorithm —
a better memory class.

### Two bugs I hit, and why correctness ran before the speed claim

1. **Rho/pi chain reversed.** The in-place chain must run *forward* through
   `PI[]/RHO[]` seeded with lane 1. I ran it backward and got a plausible-looking
   643 MH/s that produced the wrong digest.
2. **Chi read-after-write.** `a[x] = a[x] ^ (~a[x+1] & a[x+2])` needs the *original*
   row. Writing in place corrupts lanes x+1 and x+2 before they are read. Fixed by
   loading `v0..v4` per row first.

The first version reported 643.82 MH/s and was wrong. **A hash rate means nothing until
the digest matches.** Verify first, then measure.

---

## What this means per coin

| coin | algo | the optimisation that applies | status |
|---|---|---|---|
| XTM | SHA3x | scalar-register keccak | **761 MH/s vs lolMiner 256.58 — 2.97x** |
| KLS | KarlsenHashV2 | same keccak core, then the 8x8 matmul (already amortised per job) | keccak core solved; needs the Karlsen wrapper |
| IRON | FishHash | register residency, unroll | unmeasured |
| NEXA | NexaPow | scratchpad residency — memory, not compute | unmeasured |
| KRGN/NEOX/XNA | KawPow | epoch residency, `cp.async` prefetch | unmeasured |
| BEAM | BeamHashIII | sort throughput | unmeasured |
| GRIN/AE | Cuckoo graph | graph traversal | cannot run (11+ GiB) |
| 8 coins | Ethash/ProgPow | **none — DAG does not fit 6 GB** | dead at any hashrate |

---

## The rules

1. **Register residency is the whole game for permutation hashes.** 14.2x from a
   declaration change. Check `-Xptxas -v` for a non-zero stack frame before anything else.
2. **Verify the digest before believing the rate.** My first kernel was 643 MH/s and
   produced garbage.
3. **A LUT does not apply to any of these algorithms.** It replaces repeated arithmetic —
   decisions, unary functions, thresholds. Not a permutation, not a DAG read, not a
   graph search.
4. **Where the DAG does not fit, no kernel helps.** 8 coins are dead on 6 GB.

---

## Reproduce

```
cd coretex/bench
/usr/local/cuda-12.6/bin/nvcc -O3 -arch=sm_89 -Xptxas -v -c sha3_scalar.cu -o /tmp/sc.o   # 0 B stack, 111 regs
/usr/local/cuda-12.6/bin/nvcc -O3 -arch=sm_89 -o /tmp/sc sha3_scalar.cu && /tmp/sc        # ~761 MH/s
/usr/local/cuda-12.6/bin/nvcc -O3 -arch=sm_89 -o /tmp/vs verify_sha3.cu && /tmp/vs        # digest check
```

CUDA toolkit lives at `/usr/local/cuda-12.6/bin/nvcc` and is **not on PATH**. Earlier
notes claiming "no nvcc on nitro" were stale.
