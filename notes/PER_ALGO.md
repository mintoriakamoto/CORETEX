# Per-algorithm optimisation — measured

No Kerv code involved. Everything here is built in `coretex/bench/` against the
algorithm's own hot loop, and every number is verified for correctness first.

---

## HEADLINE: keccak-f1600, 761 MH/s, 2.97x faster than lolMiner

| implementation | stack | regs | rate | verified? |
|---|---:|---:|---:|:--:|
| array state, rounds rolled, **runtime index** | 200 B | 78 | 53.75 MH/s | yes |
| array state, rounds unrolled, **runtime index** | 200 B | 74 | 76.80 MH/s | yes |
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

### CORRECTION — the cause is the runtime index, not the declaration

This section originally said "the array form is addressable, so ptxas puts it in local
memory." **That is wrong**, and `bench/keccak_chain.cu` disproves it: a local
`uint64_t s[25]` indexed with *compile-time constants* gets **0 bytes stack frame** and is
scalarised into registers by ptxas. No array, no spill.

What actually forced local memory is one line in this implementation:

```cuda
int j = PI[i];  bc[0] = s[j];  s[j] = ROTL64(t, RHO[i]);   // runtime index
```

The permutation was written with `PI[24]`/`RHO[24]` lookup tables, so the state is indexed
by a value read from constant memory at run time. The compiler cannot assign a register to
`s[j]` when `j` is unknown, so all 25 words go to local memory. **That** is the 200-byte
frame — not the declaration.

| formulation | stack frame | rate |
|---|---:|---:|
| `s[25]`, **runtime** index via `PI[]`/`RHO[]` | **200 B** | 53.75 MH/s |
| `s[25]`, **compile-time** index (unrolled) | **0 B** | 1,928.66 MH/s |
| 25 named scalars | 0 B | **3,583.06 MH/s** |

So the 14.2× decomposes into two separate penalties:

| state | penalty |
|---|---:|
| local memory (runtime-indexed) | **14.2×** |
| registers, fixed `s[0..24]` mapping | **1.86×** |

**The actionable rule is not "use scalars."** It is: *unroll the index arithmetic so every
index is a compile-time constant, then check `nvcc -Xptxas -v` for a non-zero stack frame.*
If it reads `0 bytes`, you are already resident and rewriting to scalars buys 1.86×, not 14×.

Full analysis: `notes/STACK_FRAME_IS_THE_SIGNAL.md`.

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
