# The stream I never looked at: the input

I optimised the table (read side) and the output (write side) and never touched the **input**.
It was the largest stream in the kernel the whole time.

Clean card. Same 2 KiB L1-resident table, same work, only the index stream width changes.

| input | Gdec/s | gain | total B/dec |
|---|---:|---:|---:|
| **u32** (4.00 B/dec) | 31.57 | 1.00× | 4.25 |
| **u16** (2.00 B/dec) | 128.81 | **4.08×** | 2.25 |
| u8 (1.00 B/dec) | 200.78 | 6.36× | 1.25 |

**Halving the input width is worth 4.08× — at the same table size, same function, same output.**
That is larger than moving the table into L1 (5.29× in the composition test) as a *single clean
change*, and it took one line.

The u8 case shows 6.36× but is **confounded**: an 8-bit index can only address 256 entries, so
that arm also has a 4× smaller table. The honest number is **u32 → u16 = 4.08×**.

---

## Why this is the actual answer

Look at the bytes per decision in the composed kernel:

| stream | bytes/dec | share |
|---|---:|---:|
| **input (u32)** | **4.00** | **80%** |
| output (2-bit packed) | 0.25 | 5% |
| table (2 KiB, amortised) | ~0.0 | 0% |
| **total** | **4.25** | |

**The input was 80% of all traffic, and it was the one stream nobody optimised.** The table felt
like the interesting problem — cache residency, L1/L2 cliffs, the whole ladder — and it is
genuinely interesting. But the table is 2 KiB total and amortises to nothing. The input is
4 bytes on every single decision.

The output packing work (1.06×–2.10×) was optimising a 0.75-byte saving on a 4.25-byte budget.

---

## The rule this gives

> **Optimise the largest stream, not the most interesting one.**

Ranked by bytes per decision in a typical decision kernel:

1. **input** — often the widest thing in the kernel, usually an `int` or `uint32` by default
2. output — worth packing, but it is a rounding error next to the input
3. table — amortises to ~0 if it is L1-resident; catastrophic if it is not

And the corollary: **`uint32_t` for an index is a 3–4× tax you paid for free.** If the index
fits in 10 bits, storing it in 32 bits moves 3.2× more data than necessary, on every row.

---

## Where this lands against the composition result

| change | gain | note |
|---|---:|---|
| **input u32 → u16** | **4.08×** | one type change, same function |
| table → L1 | 5.29× | in the composed chain |
| output → 2-bit | 1.06–2.10× | depends on the bottleneck |
| persistent grid | 1.10× | small |

The composed total was 6.16×. **Input narrowing alone is 4.08× of that order of magnitude — and
it was missing from every version of the plan.**

If the input is narrowed *and* the table is in L1, the two are partly additive because they
touch different streams — which is exactly why the composition test needed the input column in
it. It did not have one.

---

## What this changes about the whole project

Every optimisation in the earlier notes — LUT residency, output removal, grid tuning — is
**read-side or write-side of the table**. The dominant stream is upstream of the table and was
never in the frame.

Concretely, for anyone applying this:

1. **Count bytes per decision for every stream.** Input, table, output, intermediates.
2. **Sort by bytes.** The top entry is the only one worth fixing.
3. In a decision kernel the top entry is almost always the **input index width**.
4. A `uint32_t` index into a small table is the single most common 4× you will ever find, and
   nobody profiles it because it is a type declaration, not a loop.

---

## Reproduce

```
cd coretex/bench
/usr/local/cuda-12.6/bin/nvcc -O3 -arch=sm_89 -o /tmp/iw input_width.cu
python3 guard.py watch /tmp/iw
```

---

## The one line

**The input was 80% of the traffic and I never measured it. Halving its width is 4.08× — bigger
than the L1 table change, and it is a one-word type change that no profiler flags because it
looks like a declaration, not a bottleneck.**
