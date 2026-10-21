# Result: is the 4-thread collapse a clock effect? (2026-10-21), per PREREG_clock.md

Result: NOT TESTABLE with this clock source, and the clock explanation is NOT supported by the workload.

1. Clock: /proc/cpuinfo reports 2800 MHz on every CPU at 1, 2 and 4 threads. In this VM that field is nominal and
   does not track real frequency, so the PASS/FAIL clock comparison cannot be made. No frequency was measured.
2. Throughput: a pure integer LCG workload (no memory streaming) scales near-linearly:
   1t 7.87e8/s, 2t 1.60e9/s, 4t 3.05e9/s. Efficiency at 4 threads: 0.97.

Correction to earlier results: RESULT_vecprod.md and ROADMAP attributed the 4-thread collapse (~0.6 efficiency) to
all-core clock reduction. That attribution was inferred, not measured, and this run shows a compute-bound integer
workload does NOT collapse at 4 threads. So the collapse is specific to the decision kernels (vector/streaming), not
a general 4-core clock limit. The true cause is still open. The earlier "hardware ceiling" wording should be read as
unexplained, not established.

Brain frequency: not measured here and not connected to any of this.
