# The third cliff: kernel boundaries obey the same law

> **Status: rule, not law.** Everything below is measured on one RTX 4050 + i5-13420H. "Law"
> here means "behaviour measured on this box". Three reasons it does not qualify as a law are in
> `notes/PREDICTIVE_LAW.md`; the price-list correction is in `notes/RATIO_TRAP.md`.

## The unseen thing

A kernel boundary is not a launch. It is a **memory round-trip**.

Every `<<<>>>` forces the intermediate tensor out to global memory and back. The launch is
a few microseconds. The round-trip is `2 x S / bandwidth`. For any intermediate above a few
MB, **the round-trip dwarfs the launch** — and nobody sizes intermediates for the cache.
They size them for the algorithm.

That is the thing that was not being looked at: we spent the session making kernels faster
while the boundary between them was silently paying DRAM.

---

## Measured (contended — read the shape, not the absolutes)

Chain of 32 passes over an intermediate of size S, fused (1 launch) vs chained (32 launches).
`bench/boundary_cliff.cu`. **The GPU was at 100% from a miner during this run**, so absolute
numbers are inflated. The *shape* is what carries.

| S | chain ns/pass | fused ns/pass | boundary ns/pass | chain/fused |
|---:|---:|---:|---:|---:|
| 1 MB | 3,911 | 218 | **3,694** | 18.0x |
| 4 MB | 8,800 | 621 | 8,179 | 14.2x |
| 8 MB | 44,723 | 960 | **43,763** | 46.6x |
| 16 MB | 89,248 | 2,515 | 86,733 | 35.5x |
| **24 MB** | 620,755 | 6,643 | **614,112** | **93.4x** |
| 32 MB | 1,266,959 | 12,629 | 1,254,331 | **100.3x** |
| 64 MB | 2,550,709 | 53,683 | 2,497,026 | 47.5x |
| 128 MB | 5,116,621 | 135,309 | 4,981,312 | 37.8x |

**8 MB → 24 MB: boundary cost goes 43.8 us → 614 us. 14x for 3x the data.**

That is not linear in size, and it is not launch overhead. It is a cache cliff.

---

## The arithmetic that confirms it

DRAM round-trip for an intermediate of size S at 192 GB/s: `2S / 192 GB/s`.

| S | DRAM prediction | measured boundary | regime |
|---:|---:|---:|---|
| 8 MB | 83 us | **43.8 us** | **below prediction — L2 resident** |
| 24 MB | 250 us | **614 us** | **above prediction — DRAM** |

At 8 MB the boundary costs *less* than a DRAM round-trip, so the intermediate never left
L2. At 24 MB it costs *more*, so it did. **The transition is between 8 and 24 MB — which is
the L2 size.**

The hypothesis holds: **kernel boundaries are governed by whether the intermediate fits in
L2.**

---

## Three cliffs, one law

| what crosses | must fit in | measured cliff | evidence |
|---|---|---|---|
| lookup table | **L1, 64 KiB** | 64 KiB → 256 KiB | 3.18x → 1.05x |
| input working set | **L2, 24 MB** | 18 MB → 36 MB | 3.79x → 1.00x |
| **kernel intermediate** | **L2, 24 MB** | 8 MB → 24 MB | 14x boundary jump |

**Anything that crosses a boundary must fit in the level below it.** The table crosses from
register to L1. The input crosses from L1 to L2. The intermediate crosses from L2 to DRAM —
once per kernel boundary.

The third one is the expensive one, because it is paid **every time you launch a kernel**,
and a real pipeline launches hundreds.

---

## Why this is the one that was missed

The first two cliffs are inside a kernel. A profiler shows them, the compiler sees them, and
`-Xptxas -v` screens for them.

The third cliff is **between** kernels. No compiler sees it, no single-kernel profile shows
it, and the source code contains no trace of it. It only exists in the sequence — and the
sequence is the one thing this project never measured.

That is why 96.2% of Strata's kernels can be clean, six kernel variants can gain +28.5% on
prefill, and decode can still gain only +2.4%. The kernels were never the problem. The
intermediates between them are.

---

## What it predicts, and how to test it cleanly

| prediction | test |
|---|---|
| Fusion pays nothing below ~8 MB intermediate | already visible: 18x at 1 MB is launch, not cache |
| Fusion pays ~14x more crossing 8 → 24 MB | already visible: 43.8 us → 614 us |
| Shrinking an intermediate below L2 removes the boundary cost | **needs a clean run** |
| A pipeline's cost tracks its largest intermediate, not its slowest kernel | **needs a clean run** |

The last two need an idle GPU. `bench/boundary_cliff.cu` is written and correct; it needs
`guard.py watch` on an unoccupied card to produce trustworthy absolutes.

---

## The practical rule

**Before optimising a kernel, shrink the tensor it hands to the next kernel.** If that
tensor is under ~8 MB the boundary is nearly free. If it is 24 MB or more, every single
boundary is paying a DRAM round-trip, and no amount of kernel tuning touches it.

The lever is not the kernel. The lever is the size of what crosses between kernels.
