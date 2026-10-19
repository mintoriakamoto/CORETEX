# Why the 14.2× happened, and what actually predicts it

## The correction

`notes/PER_ALGO.md` attributed keccak's 14.2× to "`uint64_t s[25]` vs 25 named scalars — the array
spills to local memory." `bench/keccak_chain.cu` tests that directly, with all three variants
verified against a Python keccak-f1600 reference:

| variant | form | stack frame | registers | depth-1 rate |
|---|---|---:|---:|---:|
| **A** | local `uint64_t s[25]`, compile-time indices | **0 B** | 70–104 | 1,928.66 MH/s |
| **B** | 25 named scalars | **0 B** | 72 | **3,583.06 MH/s** |
| **C** | `uint64_t s[25]` passed by pointer, inlined | **0 B** | 72 | — |

**None of them spills.** So the 14.2× was never about spilling, and "array vs scalars" is the
wrong description.

## The actual mechanism

`ptxas -v` on the *original* `sha3_bench.cu`, which is where 14.2× came from:

```
_Z10sha3_benchPyi:  200 bytes stack frame, 78 registers, 0 bytes spill stores/loads
```

200 bytes of stack, zero spills. That is not register pressure being evicted — it is the
**compiler deciding the array is addressable and must live in local memory.**

What made it addressable is one line:

```cuda
int j = PI[i];  bc[0] = s[j];  s[j] = ROTL64(t, RHO[i]);   // runtime index
```

The permutation was written with `PI[24]` and `RHO[24]` lookup tables, so the state is indexed by
a value read from constant memory at run time. The compiler cannot assign a register to `s[j]`
when `j` is not known at compile time, so all 25 words go to local memory and every access is a
load/store.

`keccakA` in this benchmark does the same permutation with the index arithmetic **unrolled into
constants** (`s[x + 5*y]` with `x,y` from fully-unrolled loops). Result: 0-byte stack frame, the
array is scalarised into registers, and the 14.2× disappears.

**The rule, precisely:**

> A state array stays in registers if every index is a compile-time constant after unrolling.
> Introduce one run-time index — a lookup table, a loop that is not unrolled, a pointer that
> escapes — and the whole array moves to local memory.

That is a property of the *code generation*, not of arrays, and not of the hardware. The
diagnostic is `nvcc -Xptxas -v`: **`0 bytes stack frame` means you are already resident and there
is nothing to win.** A non-zero stack frame is the signal, and its size tells you how much.

## What the array form costs even when it *is* resident

Variant A scalarises to registers (0 B stack) and still runs **1.86× slower** than variant B at
depth 1. Same 0-byte stack, 70 vs 72 registers.

The cost is instruction count from register-allocation constraints: a fixed `s[0..24]` mapping
forces the compiler to shuffle values between fixed registers each round, where named scalars let
it assign freely. **That is the floor of the array penalty when nothing spills: ~1.9×, not 14×.**

So there are two distinct penalties and they are often conflated:

| state | stack frame | penalty vs scalars |
|---|---:|---:|
| local memory (runtime-indexed) | 200 B | **14.2×** |
| registers, fixed mapping | 0 B | **1.86×** |
| named scalars | 0 B | 1.00× |

## Does it compose along a serial chain? Yes — it grows

Chain the same permutation D times, feeding the digest forward:

| depth | A array MH/s | B scalar MH/s | gain |
|---:|---:|---:|---:|
| 1 | 1,928.66 | 3,583.06 | **1.86×** |
| 2 | 907.50 | 1,816.41 | 2.00× |
| 4 | 430.72 | 914.73 | 2.12× |
| 8 | 212.02 | 586.25 | **2.77×** |

**The gain grows with depth**, unlike the composition result in `WINS_DONT_COMPOSE.md` where four
independent levers multiplied to 105× but measured 6.16×. The difference: those were four
*different* mechanisms competing for one bottleneck. These are eight *identical* stages each
paying the same per-stage tax, so the tax accumulates.

That is the X11 answer. X11 is eleven serial permutations. If each one is written with a
runtime-indexed state array, the penalty is per-stage and compounds — so X11 is the highest-value
target in the corpus, and it is worth **more** than the single-stage number, not less.

## The screen for all 233 hash implementations in the corpus

Do not read the source and guess. Compile it and look at one line:

```
nvcc -Xptxas -v -c <impl>.cu 2>&1 | grep 'stack frame'
```

| output | verdict |
|---|---|
| `0 bytes stack frame` | already resident — rewrite buys ≤1.9×, usually not worth it |
| `200 bytes stack frame` (or any 8×25) | local memory — rewrite buys **~14×** per stage |
| non-zero and *growing* with a longer chain | the X11 case — the win compounds |

The corpus's X11 tree (`DASH(2014)/.../src/crypto/x11/`) is the largest single target because it
is eleven chained stages in one algorithm, used by a live chain, with source already on disk.

**Unmeasured for X11. This note establishes the mechanism and the diagnostic; it does not claim
the number.**

## Reproduce

```
cd coretex/bench
nvcc -O3 -arch=sm_89 -o /tmp/kc keccak_chain.cu && /tmp/kc
nvcc -O3 -arch=sm_89 -Xptxas -v -c keccak_chain.cu -o /tmp/kc.o 2>&1 | grep -E 'Function|stack frame|registers'
nvcc -O3 -arch=sm_89 -Xptxas -v -c sha3_bench.cu   -o /tmp/s3.o 2>&1 | grep -E 'Function|stack frame'
```

The correctness gate in `keccak_chain.cu` compares all three variants against each other across
4,194,304 words before any timing runs — two hand-unrolled rho/pi tables were wrong before it was
added, and the gate caught both.
