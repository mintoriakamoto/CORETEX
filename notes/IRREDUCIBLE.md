# What we were not seeing: every cliff I measured was a different program

## The test

Working set fixed at **256 KiB and irreducible** — the function needs that table. Apply every
lever that does not change what the kernel computes. Clean card, all variants warmed.

| lever | Gdec/s | gain |
|---|---:|---:|
| base (u8 out, full grid) | 24.38 | 1.00× |
| + `__ldg` (read-only path) | 24.44 | **1.00×** |
| + packed 2-bit output | 24.65 | **1.01×** |
| + persistent grid + L2 policy | 24.67 | **1.01×** |

**Everything available: 1.01×.**

---

## What this means for every number in this repo

Compare with the same test when the table *was* shrunk:

| table | Gdec/s | "gain" |
|---|---:|---:|
| 256 KiB (irreducible) | 24.38 | 1.00× |
| **2 KiB (a different function)** | **140.27** | **5.75×** |

The 5.75× was never an optimisation. **It was a smaller table — which is a different program
computing different answers.**

I have been measuring *"what does the hardware pay for a large working set"* and reporting it as
*"what can you win."* Those are not the same question, and the second one is the only one that
matters.

> **A speedup is available only if you can change WHERE the data lives without changing HOW MUCH
> of it there is. Changing how much is changing the problem, not optimising it.**

---

## Which measurements survive that test

| result | changes placement? | changes size? | available? |
|---|---|---|---|
| keccak array → named scalars (14.2×) | **yes** — 200 B → 200 B | no | **YES** |
| Threefish array → scalars (16.04×) | **yes** — 64 B → 64 B | no | **YES** |
| table 256 KiB → 2 KiB (5.75×) | yes | **YES** | **NO** |
| input 36 MiB → 18 MiB (3.79×) | yes | **YES** | **NO** |
| input u32 → u16 (1.50×) | yes | **YES** | **NO** |
| L2 persistence, tuned (1.23×) | **yes** — size unchanged | no | **YES** |
| output packing (1.01–2.10×) | yes | yes (fewer bytes) | marginal |
| `__constant__` (−18.5×) | yes | no | trap |

**Only three of the eight are real optimisations.** The two large ones are the keccak and
Threefish results — and both were *placement* changes on a working set that was already 200 bytes.

---

## Why the two real ones worked

keccak's state is 25 × 8 B = **200 bytes**. It is already tiny. The array was addressable, so the
compiler spilled it to local memory (DRAM-backed). Declaring named scalars moved the *same 200
bytes* from local memory to registers.

**Same size. Different placement. 14.2×.**

That is the only kind of win that generalises, and it is available precisely when the working set
is already small enough to fit — which is the opposite of the intuition the cliffs suggest.

---

## The reframed picture

| situation | what is available |
|---|---|
| working set already fits, but is badly placed | **up to 15×** (real) |
| working set just over a level, and fixed | **~1.0–1.2×** (persistence only) |
| working set reducible | the cliff price — **but you changed the problem** |
| working set irreducible and far over | **nothing. 1.01× measured.** |

For phi-2 that last row is the truth: 1.66 GiB of weights, irreducible, **80% of DRAM peak,
1.26× headroom.** The single real-workload measurement in this entire project agrees with this
table and disagrees with every synthetic cliff number.

---

## The mistake, named

I optimised **the same kernel shape** — gather from an array with random indices — roughly ten
times, each time varying the working-set size, and each time reported the size change as a
speedup. Ten benchmarks, one question, answered wrongly each time.

The question I should have asked first, before any of it:

> **Can the working set be made smaller without changing the answer?**

If no: the ceiling is ~1.01×, measured, and no amount of layout, packing, grid tuning, constant
memory or cache policy changes it.

If yes: you are not optimising, you are redefining the problem — and you should say so, because
the comparison is no longer like-for-like.

---

## What is genuinely left

1. **Find kernels whose state is small but badly placed** — spilled to local memory, or sitting in
   DRAM when it would fit in L1. That is the 15× class. It is real and it is rare.
2. **L2 persistence** for a fixed set just over L2 — 1.23×, no code change.
3. **Accept 1.01×** where the working set is irreducible. That is not a failure to optimise; it is
   the hardware telling you the problem is already at its floor.

---

## Reproduce

```
cd coretex/bench
nvcc -O3 -arch=sm_89 -o /tmp/irr irreducible.cu
python3 guard.py watch /tmp/irr      # 1.00x, 1.00x, 1.01x, 1.01x
```

---

## The one line

**Every large "gain" in this repo came from shrinking the working set, which is a different
program. With the working set fixed and irreducible, every lever measures 1.00–1.01×. The only
real wins are placement changes on already-tiny state — keccak 14.2×, Threefish 16.04× — and
that is the whole list.**
