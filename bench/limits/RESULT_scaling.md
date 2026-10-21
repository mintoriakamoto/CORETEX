# Result: does fusion break the DRAM wall? (2026-10-21), per PREREG_scaling.md

Idle machine (load 0.01), n=2^28, best of 7. Source: bench/limits/results_scaling.txt.

| threads | P0 stored rate | P0 efficiency | P2 fused rate | P2 efficiency |
|---|---|---|---|---|
| 1 | 1.69e9/s | 1.000 | 5.17e9/s | 1.000 |
| 2 | 3.23e9/s | 0.956 | 10.15e9/s | 0.982 |
| 4 | 5.77e9/s | 0.854 | 15.87e9/s | 0.767 |

Pre-registered rule: P2 4-thread efficiency higher than P0 by >= 0.15. Measured: P2 is LOWER by 0.086. **FAIL.**

Finding: fusion is 3.0-3.2x faster in absolute terms (confirmed again here) but it does NOT scale better with
cores. At 2 threads fused scales slightly better (0.982 vs 0.956); at 4 threads it scales worse (0.767 vs 0.854).
Interpretation: removing the input read did not move the kernel out of the bus-bound regime - the 1-bit output
writes plus register generation still contend on the shared path at 4 threads on this 4-vCPU part. Fusion lowers
the constant (3x less traffic) but does not change the asymptote. The DRAM wall is not broken; it is moved down.
This matches NUMBERS.md section 3: the arithmetic is free, speed equals bytes moved. Fewer bytes, same wall.
