# Different units do different things — measured crossover at ~57,000 operations

Same 32 KiB table, same gathers, both L1-resident. Only the problem size changes.

| N gathers | CPU (12 thr) | GPU | winner |
|---:|---:|---:|---|
| 1,000 | **6.58** | 0.35 | **CPU 19×** |
| 4,000 | **6.9** | 1.30 | CPU 5× |
| 16,000 | **17.02** | 5.21 | **CPU 3.3×** |
| 65,536 | 9.9 | 16.00 | GPU 1.6× |
| 262,144 | 12.66 | 36.57 | GPU 2.9× |
| 1,048,576 | 9.39 | 78.77 | GPU 8.4× |
| 4,194,304 | 3.15 | **97.60** | **GPU 31×** |
| 16,777,216 | 4.81 | 31.80 | GPU 6.6× |

**Crossover: ~57,000 gathers.**

```
CPU: N / 17e9
GPU: 2.8 us launch + N / 100e9
equal at N = 57,000
```

Below it the CPU wins by up to **19×**. Above it the GPU wins by up to **31×**.

---

## Why this is the missing axis

The classifier so far answers *what is available*. This adds *on which unit* — and the answer is
not "the GPU, obviously."

| regime | run it on | because |
|---|---|---|
| < ~57k operations | **CPU** | GPU launch (2.8 µs) exceeds the whole computation |
| > ~57k operations | **GPU** | 524,288 threads beat 12 |
| working set 1–24 MiB, cache-bound | **CPU** | DRAM→L2 is 21.81× on CPU vs 2.48× on GPU |
| state ≤ 40 KiB, spilled | **CPU** | DRAM→L1 is 60.75× on CPU vs 14.98× on GPU |

**Two of the four rows say CPU, and they are the two the industry never considers.**

---

## The bug that hid this

First measurement said the GPU won at **every** size, including N=1000. That contradicted the
ladder (CPU L1 = 1.82 ns vs GPU L1 = 12.9 ns, so the CPU must win small problems).

Cause: `#pragma omp parallel for` inside the timed loop paid **fork/join overhead (~10–15 µs)
on every repetition**, making the CPU look 10× slower than it is. The gather itself is ~1 ns.

Fix: hoist the parallel region so threads persist across all repetitions, with a single barrier
pair per measurement. CPU went from 0.06 → **6.58 Ggather/s at N=1000 — a 110× correction.**

**Bug #15.** The wrong version produced a clean, monotonic, entirely plausible table. Nothing
about it looked broken. It was caught only because it disagreed with the independently measured
ladder.

---

## What this changes about every earlier conclusion

The 717 ns scalar decision in the kerv engine, measured on the GPU path, would be **faster on
the CPU**: the GPU launch alone is 2.8 µs, four times the whole decision.

That is consistent with the dispatch audit: `scalar_decision` 717 ns, `pre_hook_dispatch`
146,812 ns. The work is tiny; the machinery around it is enormous. **Tiny work belongs on the
CPU, where there is no launch.**

And it explains why Strata's decode is dispatch-bound: it is running a chain of kernels whose
individual work is small relative to the launch cost.

---

## The two-axis classifier

```
axis 1: what class is the working set?   -> available speedup (0.01x .. 15x)
axis 2: how big is the operation?        -> which unit (CPU below ~57k ops)
```

Both axes must be answered before optimising. Getting axis 1 right and axis 2 wrong means
optimising a kernel that should not have been a kernel.

---

## Reproduce

```
cd coretex/bench
gcc -O3 -fopenmp -o /tmp/cg cpu_gather.c
nvcc -O3 -arch=sm_89 -o /tmp/gg gpu_gather.cu
for n in 1000 16000 262144 4194304; do /tmp/cg $n; /tmp/gg $n; done
```

---

## The one line

**Below ~57,000 operations the CPU beats the GPU by up to 19×; above it the GPU wins by up to
31×. The crossover is set by the 2.8 µs launch, not by compute — and the first measurement hid
it behind OpenMP fork/join overhead, producing a clean table that was entirely wrong.**
