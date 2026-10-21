# H9 result (2026-10-21 18:00 UTC), per PREREG.md

Machine: Intel Xeon @ 2.80 GHz, 4 vCPU; L1d 32 KiB/core, L2 1 MiB/core, L3 33 MiB shared. Load avg 0.10 before,
0.78 after (the run itself). Guard self-test: exit 2 (fires). Source: bench/residency/results.txt. 2^27 lookups, median of 5.

| table | lookup ns | sequential ns/byte |
|---|---|---|
| 4 KiB | 1.315 | 0.579 |
| 32 KiB | 1.346 | 0.471 |
| 512 KiB | 1.424 | 0.467 |
| 8 MiB | 10.427 | 0.492 |
| 128 MiB | 20.334 | 0.514 |

Rule 1 (slower past each cache capacity): 512 KiB > 32 KiB, 8 MiB > 512 KiB, 128 MiB > 8 MiB. Holds.
Rule 2 (sequential within 20% of lookup at 4 KiB): 0.579 vs 1.315 ns, a 2.27x gap. Fails.
**Overall: FAIL.** Rule 2 was badly chosen (vectorized sequential reads are much cheaper than dependent
random lookups), but it was pre-registered, so the result stands as a failure.

Observation (not gated): random lookups into a 512 KiB table (L2) cost only 8% more than a 4 KiB table (L1),
while 8 MiB (L3) costs 7.9x and 128 MiB (DRAM) 15.5x. A LUT network up to about 1 MiB of tables stays in the fast regime.
