# The wins do not compose — and the same optimisation measures 2.10× or 1.06×

Four optimisations that all individually showed large gains, applied to **one** decision kernel,
cumulatively. Clean card.

| version | Gdec/s | cumulative | 
|---|---:|---:|
| **V0** baseline — u8 out, 256 KiB table, full grid | 23.09 | 1.00× |
| **V1** + packed output (0.25 B/dec) | 24.50 | **1.06×** |
| **V2** + table in L1 (2 KiB) | 129.62 | **5.61×** |
| **V3** + persistent grid (320 programs) | 142.28 | **6.16×** |

**Product of the individual wins would be ~105×. Measured total: 6.16×.** A **17× composition gap.**

---

## The demonstration that matters

The same optimisation — packing the output from 1 byte to 0.25 byte — measured **two different
values in two runs**, because the table size differed:

| condition | packing gain |
|---|---:|
| table already L1-resident (2 KiB) | **2.10×** |
| table over L1 (256 KiB) | **1.06×** |

**An optimisation's value is not a property of the optimisation. It is a property of what the
current bottleneck is.**

With a small table the output writes dominated, so packing paid 2.10×. With a big table the
table dominated, so packing paid almost nothing — the writes were never the constraint.

Every "1.24–1.99× output removal" and "3.79× LUT" figure in the project was measured in
isolation, against a specific baseline, and **cannot be added or multiplied with the others.**

---

## The rule

> **You fix one bottleneck and the next one appears. The total gain is set by the single
> largest bottleneck in the chain, not by the sum of the fixes.**

This is Amdahl's law with the numbers attached, and it is the thing every transcript in this
project got wrong. They listed wins as if they were additive:

- 1.00× arithmetic
- 1.24–1.99× output removal
- 1.74× grid tuning
- 3.79× LUT residency
- 14–16× register residency

**You cannot have all of them.** They are withdrawals from one account — bytes moved per
decision — and the account has a floor.

---

## What the cumulative curve actually shows

| step | gain | what it fixed |
|---|---:|---|
| V0 → V1 | 1.06× | output traffic — **not the bottleneck, so nothing** |
| V1 → V2 | **5.29×** | table residency — **this was the bottleneck** |
| V2 → V3 | 1.10× | grid/launch — small, real |

The single step that mattered was **moving the table into L1: 5.29×**. Everything else together
was 1.16×.

**Find the bottleneck, fix it once, stop.** The other three changes in this file were nearly
worthless because they were not the constraint.

---

## Why this matters more than any individual win

Every number in the earlier notes is correct *in its own context*. The error was never in the
measurement — it was in believing they stack.

Concretely, for anyone reading this repo:

- If your table is over L1, **fix the table first.** It is worth ~5×.
- If your table is already in L1, the output write is worth ~2×.
- If both are fixed, the grid is worth ~1.1×.
- **Nothing is worth 14× unless your state is spilling to local memory**, which is a different
  problem with a different fix.

---

## Bugs found measuring this

| # | bug | symptom |
|---|---|---|
| 12 | indices spanned only 2 KiB, so the "256 KiB table" arm never touched it | both arms hit the same L1 region; V0 looked 2.4× slower than it was, and the L1 win vanished |

Caught because the result contradicted a measurement taken an hour earlier — packing showed
2.10× there and 2.08× here, which meant the table was not being exercised. Fixing the index
distribution changed the conclusion completely: packing went 2.10× → 1.06×, and the L1 table
went 0.00× → 5.29×.

**That is the twelfth bug, and the same test caught it: does this agree with an independent
measurement?**

---

## Reproduce

```
cd coretex/bench
/usr/local/cuda-12.6/bin/nvcc -O3 -arch=sm_89 -o /tmp/dwc do_wins_compose.cu
python3 guard.py watch /tmp/dwc
```

---

## The one line

**The wins are not additive. Fixing the biggest bottleneck is worth 5.3×; the other three
fixes together are worth 1.16×. And the same optimisation measures 2.10× or 1.06× depending on
which bottleneck is currently in front of it.**
