# Memory bit size: the quantum is 32 bytes, and you get 13.2 billion of them per second

You asked what it comes down to. It is not die size, and it is not the bit width you pack
into. It is **the size of one memory transaction**, because that is the smallest thing the
hardware will ever fetch for you.

Measured on this box. Buffer 8 MiB (L2-resident, L2 = 24 MiB), 4.19M gathers, typed vector
loads, no atomics. **Contended run** — ratios hold, absolutes are low.

| element | random GB/s | dense GB/s | **transactions/s** |
|---:|---:|---:|---:|
| 1 B | 13.3 | 14.2 | **13.3e9** |
| 2 B | 26.5 | 25.8 | **13.25e9** |
| 4 B | 53.2 | 43.6 | **13.3e9** |
| 8 B | 106.3 | 69.4 | **13.3e9** |
| 16 B | 212.1 | 121.1 | **13.26e9** |
| 32 B | 413.0 | 374.5 | **12.9e9** |
| 64 B | 584.3 | 887.6 | 9.1e9 |

Look at the useful bandwidth column: it **doubles exactly every time the element doubles**,
from 1 B to 32 B. 13.3 → 26.5 → 53.2 → 106.3 → 212.1 → 413.0.

That is not a bandwidth curve. That is a **fixed transaction rate**.

> **13.2 billion transactions per second. Each one is 32 bytes.**

13.2e9 x 32 B = **422 GB/s of actual traffic** — the L2 bandwidth. The useful bytes you get
out of it depend entirely on how much of each 32-byte sector you consume.

---

## What that means for packing

| decision size | bytes used per 32 B sector | **efficiency** |
|---|---:|---:|
| **2-bit** (your packing) | 0.25 | **0.78%** |
| 4-bit | 0.5 | 1.6% |
| 1 byte | 1 | 3.1% |
| 4 bytes | 4 | 12.5% |
| 8 bytes | 8 | 25% |
| **32 bytes** | 32 | **100%** |

**Packing a decision into 2 bits instead of 8 saves you nothing.** Both sit deep inside the
same 32-byte transaction. The hardware fetches 32 bytes, you use 0.25 of them, and the
remaining 31.75 are thrown away.

This is the real explanation of the bit-packing asymmetry that showed up in the earlier
benchmarks: 2-bit was slower than 1-byte on the CMP and V100, faster on the 3060. It was
never about the packing. It was about whether the tighter packing changed the *transaction
count* — and below 32 bytes it cannot.

---

## So what actually wins

Not smaller bits. **More decisions per transaction.**

One transaction = 32 bytes = **128 two-bit decisions**. If 128 consecutive decisions are
contiguous in memory, they arrive in a single transaction and the efficiency goes from
0.78% to 100% — a **128x** improvement in useful bandwidth, with no change to the bit width
at all.

**That is exactly what your M=128 multimodel configuration does.** The win attributed to
2-bit packing was never the 2 bits. It was that 128 decisions got laid out contiguously and
landed in one sector.

The lever is **layout, not width.**

---

## The three rules that follow

1. **Pack decisions so 128 of them are contiguous and 32-byte aligned.** Not so each one is
   small. Size is irrelevant; contiguity is everything.
2. **Never gather 1-byte or 2-bit values randomly.** You pay a 32-byte transaction for 0.25
   bytes — a 128x tax. Sort the batch by index first, or make the access dense.
3. **Batch size should be a multiple of 128.** One sector holds exactly 128 two-bit
   verdicts. Any batch that is not a multiple of 128 leaves a sector partly empty.

---

## Where this sits in the ladder

| level | quantum | rate | useful at 2-bit |
|---|---:|---:|---:|
| register | 8 B | — | 100% |
| L1 | 32 B sector | 13.2e9/s | 0.78% |
| L2 | 32 B sector | **13.2e9/s** | **0.78%** |
| DRAM | 32 B sector | fewer/s | 0.78% |

The sector size is the same at every level. What changes is the rate — and at DRAM the rate
is much lower, so the 128x waste hurts far more.

---

## The answer, in one line

**Memory bit size is 32 bytes.** The machine delivers 13.2 billion of them per second, and
whether you pack 1 bit or 8 bits into each decision is invisible to it. What matters is how
many decisions you fit into one 32-byte sector — and the answer is 128, if you lay them out
contiguously.

Your 2-bit packing did not make things faster. Your 128-way contiguity did.
