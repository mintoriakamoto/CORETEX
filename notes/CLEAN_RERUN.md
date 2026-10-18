# Clean re-run: the three void numbers, measured on an idle card

`guard.py` reported IDLE (0% util, 210 MHz, 1.6 W) and all three were re-measured.

| number | contended | **clean** | error factor |
|---|---:|---:|---:|
| empty kernel launch | 2.7 µs | **1.404 µs** | 1.9× |
| 1000-kernel chain vs 1 fused | 91× | **79.81×** | 1.14× |
| **phi-2 decode** | **12.87 tok/s** | **85.73 tok/s** | **6.7×** |
| phi-2 prefill | 646 tok/s | **1828 tok/s** | 2.8× |

**Decode was understated by 6.7×.** Every conclusion drawn from the contended decode number
was wrong, including one of mine.

---

## The correction I have to own

From the contended run I computed decode at **23 GB/s = 12% of DRAM peak** and concluded
*"decode is not at the memory wall, there is 8× headroom."*

Clean:

```
1.66 GiB model = 1.782 GB, moved once per token
85.73 tok/s x 1.782 GB = 153 GB/s effective
153 / ~192 GB/s peak = 80% of DRAM bandwidth
```

**Decode is at 80% of DRAM peak. It is at the memory wall, and there is ~20% headroom, not 8×.**

The original thesis was right and my contended measurement had refuted it incorrectly. A
measurement taken on a busy card did not just add noise — it inverted the conclusion.

---

## The third cliff, clean

Chain of 32 passes over an intermediate of size S, fused vs chained:

| S | boundary ns/pass | chain/fused |
|---:|---:|---:|
| 1 MB | 3,981 | 21.7× |
| 4 MB | 9,006 | 19.0× |
| 8 MB | 16,260 | 15.9× |
| 16 MB | 31,744 | 19.1× |
| **24 MB** | **181,786** | **31.5×** |
| 32 MB | 448,492 | 31.6× |
| 64 MB | 826,633 | 34.0× |
| 128 MB | 1,560,594 | 31.7× |

**16 MB → 24 MB: 31.7 µs → 181.8 µs. A 5.7× jump for 1.5× the data.**

The contended run showed a 14× jump at the same boundary; clean it is **5.7×**, and the
boundary is sharper — it sits exactly between 16 and 24 MB, which is the L2 size.

Below the cliff, boundary cost scales linearly with S (launch + L2 round-trip). Above it, the
intermediate goes to DRAM and the cost quadruples. **Fusion pays 2× more above the cliff than
below it** (31.5× vs ~19×).

---

## What the clean numbers say about the whole thesis

| claim | verdict |
|---|---|
| "decode is memory-bound" | **CONFIRMED** — 80% of DRAM peak |
| "kernel boundaries cost a memory round-trip, not a launch" | **CONFIRMED** — 5.7× cliff at L2 |
| "fusion helps" | **CONFIRMED** — 15.9× to 34× depending on intermediate size |
| "there is 8× headroom in decode" | **WRONG — my error, from a contended run** |

The one thing this changes: **decode has ~20% headroom, so kernel work on a decode path is
worth at most 1.25×.** That is why Strata's decode gained +2.4% across six variants — the
kernel was never the problem and the bandwidth was already 80% used.

---

## The lesson, which is the actual result

Three of the last four numbers I published were wrong because the card was busy, and the
errors were **1.9×, 6.7× and 2.8×** — not noise, but large enough to invert conclusions.

`guard.py` exists because of this. Every benchmark in this repo now goes through it, and any
number taken without it is marked. The contaminated run cost more time than re-measuring did.
