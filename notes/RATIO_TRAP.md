# The ratio trap: the cliff price and the throughput move in opposite directions

> **Status: rule, not law.** Everything below is measured on one RTX 4050 + i5-13420H. "Law"
> here means "behaviour measured on this box". Three reasons it does not qualify as a law are in
> `notes/PREDICTIVE_LAW.md`; the price-list correction is in `notes/RATIO_TRAP.md`.

## What I got wrong

`PREDICTIVE_LAW.md` states the biggest available win on this machine is **CPU DRAM → L1 at
60.75×**, and concludes the CPU has 4× more headroom than the GPU's 14.98×.

That number is real. It is also **measured at one miss in flight**, which is the slowest
configuration the machine can run in. Reported as a ceiling, it is misleading.

## The measurement

`bench/cpu_cliff_ab.c` — interleaved A/B (32 KiB table vs 64 MiB table) inside one process, min
over 7 rounds, so the load on the box averages out of the ratio instead of being compared across
two different moments. Both arms run identical ALU, so the ratio is the table's placement alone.

Threads = 12, i5-13420H.

| ILP chains/thread | DRAM ns/gather | **absolute G/s @ DRAM** | L1 ns/gather | **reported ratio** |
|---:|---:|---:|---:|---:|
| 1 | 10.71 | **0.093** | 0.623 | **17.18×** |
| 2 | 5.81 | 0.172 | 0.403 | 14.41× |
| 4 | 3.86 | 0.259 | 0.378 | 10.21× |
| 8 | 3.10 | 0.323 | 0.375 | 8.26× |
| 16 | 2.83 | **0.353** | 0.366 | **7.75×** |

**Read the two bold columns together.** Going from 1 chain to 16 chains makes the kernel
**3.8× faster in absolute terms** while the number everyone would report — the speedup ratio —
**falls by 2.2×**.

The ratio and the throughput are inversely related. That is not a quirk of this box; it is what
the ratio is made of.

## Why

The ratio is `latency(far) / latency(near)`. The numerator is a latency, and a latency is
something you can *hide* — by having other misses in flight. The denominator is a throughput,
and a throughput is not hideable. So:

```
ratio(depth) = (far_latency / depth_amortisation) / near_throughput
```

As depth rises, the numerator collapses and the denominator does not move. The ratio falls. But
the *time* falls too, because the work is still being done — it is just overlapped.

**Maximising the ratio means minimising the parallelism, which means maximising the runtime.**
Anyone optimising toward the ratio is optimising toward the slowest configuration that still
produces a number.

## The same effect on the ladder

`bench/cpu_ladder.c`, single-cycle pointer chase, re-run today:

| table | ns/step |
|---|---:|
| 32 KiB | **1.09** |
| 128 MiB | **98.27** |

Ratio: **90.2×**. That is the honest pure-latency figure — one dependent load, no ALU in the
loop, nothing to overlap. It is also a program that does **0.010 G/s**.

The 60.75× in `PREDICTIVE_LAW.md` and the 90.2× here are the same measurement at two levels of
cleanliness. Both are true. Neither is achievable in a kernel that does useful work, because a
kernel that does useful work has instructions in the loop, and instructions are the ILP that
eats the numerator.

**The price list was a latency table mislabelled as a speedup table.**

## What the price list should say

| crossing | price at 1 miss in flight | price at realistic ILP | what it buys |
|---|---:|---:|---|
| CPU DRAM → L1 | 60–90× | **7.8×** | 0.093 → 0.353 G/s |
| GPU DRAM → L1 | 14.98× | 14.98× (already saturated) | — |
| GPU local mem → register | 14.98× | **14.20×** (keccak) | 761 MH/s |
| GPU L2 → L1 (table) | 6.05× | 3.79× | 36 → 140 Gdec/s |

**The GPU's numbers barely move because the GPU is always at maximum parallelism.** 524,288
threads is not an ILP choice, it is the only mode it has. The CPU's numbers move by an order of
magnitude because 12 threads with 1 chain each is 12 misses in flight, and 12 threads with 16
chains each is 192.

So the comparison in `PREDICTIVE_LAW.md` — "the CPU has 21.81× of headroom, the GPU 2.48×, the
CPU is the better target by 8.8×" — **compared an unamortised CPU number to an amortised GPU
number.** Corrected, the CPU's advantage over the GPU for a 1–24 MB working set is real but
much smaller than stated.

---

## The rule that survives this correction

A cliff's price is set by **how much independent work the algorithm has to hide the latency
with**. Not by the hardware, not by the cache size, not by the byte width.

| algorithm | dependency structure | ILP available | measured gain from placement |
|---|---|---:|---:|
| keccak-f1600 | 24 rounds, each depends on the last | **0** | **14.20×** |
| Threefish | 72 rounds, serial | **0** | **16.04×** |
| SHA-256 | 64 rounds, serial, **no spill to remove** | 0 | **1.033×** |
| decision gather | independent rows | **huge** | **3.79×** (table L1) |
| input width u32→u16 | independent rows | huge | **1.50×** |
| phi-2 decode | serial attention | low | **1.26×** headroom left |

**Serial algorithms get 14–90× from placement. Parallel algorithms get 1.0–4×.** Same hardware,
same caches, same technique. The difference is entirely whether the algorithm has anything to
overlap with.

This is why SHA-256 got 1.03× while keccak got 14.2× on the *same* rewrite: keccak had a 200-byte
spill to remove, SHA-256 had nothing to move. Placement only pays when there is something in the
wrong place **and** no parallelism to hide it.

---

## The three-line version

1. **The reported speedup ratio is maximised by removing parallelism, so optimising for it makes
   the program slower.** 16 chains = 3.8× more throughput at 0.45× the reported gain.
2. **The price of a cliff is not a hardware constant — it is `far_latency / near_throughput`
   divided by the ILP your algorithm can supply.** A serial hash gets 14–90×; a parallel gather
   gets 1–4×.
3. **Therefore: classify the workload by dependency depth before measuring anything.** If it is
   serial, placement is the whole game. If it is parallel, placement is worth ~1×, and the only
   lever left is absolute bytes moved.

## Reproduce

```
cd coretex/bench
gcc -O3 -march=native -fopenmp -o /tmp/ccab cpu_cliff_ab.c
gcc -O3 -march=native -o /tmp/cl cpu_ladder.c
/tmp/ccab 400000 12 7      # the table above
/tmp/cl                    # 1.09 ns L1, 98.27 ns DRAM
```

Both must be run with the box otherwise idle — a miner at 735% CPU was running during the first
attempt and produced 13.48× at 1 chain instead of 17.18×.
