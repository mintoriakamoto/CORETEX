# qsa_decode_attn: the 384 B is real, but it is not worth 14x

Executed on the deepest spiller in the Strata engine. The result **corrects the law**.

---

## What the spill actually is

`qsa_decode_attn.cu:134`, inside the `LANE_CELL` score path:

```cpp
constexpr int HPT = G * CHUNK / THREADS;   // = 3
float a[HPT][32];                          // 3 x 32 x 4 B = 384 B
```

`HPT = 3`, so `a[3][32]` is exactly **384 bytes** — the measured stack frame. The array
holds 3 heads x 32 lane-partials, and exists only to run a butterfly reduction
(`a[l] += a[l+o]` for o = 16..1). The template instantiates 4 KV_MODE variants, which is
why the audit found 4 kernels at 384 B.

It is on the score path, so it is hot in the sense that it runs every chunk.

---

## Three ways to remove it, measured

| variant | stack frame | registers | throughput | vs array |
|---|---:|---:|---:|---:|
| **A** array `a[3][32]` (current) | **384 B** | 128 | 458.89 Mscore/s | 1.00x |
| **B** 96 named scalars | **0 B** | 128 | 571.72 Mscore/s | **1.25x** |
| **C** 3 passes x 32 scalars, k8 reloaded | 176 B + 44 B spill | 255 | 692.60 Mscore/s | **1.51x** |

All three **BIT-EXACT** (`185.448914`), which matters: the butterfly order is preserved, so
the change does not alter results.

---

## The law does not transfer, and that is the finding

The ladder predicted 14–16x. The measurement is **1.25x**.

That is not a failure of the ladder — it is a boundary condition the ladder did not state.
Look at what differs from keccak and Threefish:

| kernel | local array access pattern | gain |
|---|---|---:|
| keccak | 25 lanes read and written **every round**, dependent chain, 24 rounds | **14.2x** |
| Threefish | 8 words read and written **every round**, dependent chain, 72 rounds | **16.04x** |
| qsa_decode_attn | 96 partials **written once, read once** in a single butterfly | **1.25x** |

**A stack frame means spill exists. It does not mean the spill is on the dependent critical
path.** Keccak and Threefish touch local memory hundreds of times per hash in a serial
chain, so each access is a full round trip. This array is filled once and reduced once —
96 sequential writes, then 96 sequential reads. Cheap.

---

## The corrected law

> Register residency pays the price of the level it removes **per dependent access**. A
> buffer touched once per iteration pays once. A state array touched every round pays every
> round.

So the screen needs **two** signals, not one:

1. **Stack frame > 0** — spill exists. (cheap, `-Xptxas -v`)
2. **Access frequency in the dependent chain** — whether it is touched once or per-round.
   (needs reading the loop, or counting local loads/stores in SASS)

Stack frame alone ranks keccak (14x) and this kernel (1.25x) identically. The second signal
separates them.

---

## The counterintuitive result

**Variant C — which still spills — is the fastest at 1.51x.**

It splits the work into 3 passes of 32 partials instead of 1 pass of 96. Fewer live values
per iteration means better ILP, which outweighs both the spill and 3x the `load8` calls.

But C's advantage **may not transfer to the real kernel**. My `load8` is a plain copy; the
real one **dequantizes** (F16 / INT8 / Q4_0 with per-group scales). Tripling a dequantizing
load is far more expensive than tripling a copy. In the real kernel, B is the safe
recommendation and C needs measuring against the actual pool reads.

---

## What to change, if anything

`float a[HPT][32]` → 96 named scalars, generated and fully unrolled. Measured:

- **0 bytes stack frame** (was 384)
- **same 128 registers** (no occupancy cost)
- **1.25x** on the score path
- **bit-exact**

That is a real but small win on one kernel in the decode path — consistent with the fact
that Strata's whole decode gained only +2.4% across six variants. The engine was already
right; this is 1.25x on one of 922 kernels, not a rewrite.

---

## Bug #5, caught by the same prediction

The first run of this benchmark reported **150x** (162,436 Mscore/s = ~120 TFLOPs on a
15-TFLOP card). Impossible. The compiler had hoisted the pure `score(q,k)` call out of the
`reps` loop and multiplied — loop-invariant code motion. Fixed by varying the `k` pointer
per iteration; the real number is 1.25x.

**Five bugs this session, all producing plausible numbers, three of them producing numbers
that looked like wins.** Every one was caught by asking whether the result was physically
possible or matched an independent prediction.

---

## Reproduce

```
cd coretex/bench
N=/usr/local/cuda-12.6/bin/nvcc
$N -O3 -arch=sm_89 -Xptxas -v -c lanecell_variants.cu -o /tmp/l.o   # 384 B / 0 B / 176 B
$N -O3 -arch=sm_89 -o /tmp/lc lanecell_variants.cu && /tmp/lc        # BIT-EXACT, 1.25x / 1.51x
```
