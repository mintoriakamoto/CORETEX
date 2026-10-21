# Pre-registration: is the 4-thread collapse a clock-frequency effect? (2026-10-21)

Earlier claim (RESULT_vecprod.md) that the 4-thread collapse is all-core clock reduction was inferred, not measured.
Test it: measure effective clock (MHz from /proc/cpuinfo, sampled during the run) and throughput of a fixed
integer workload at 1, 2, 4 threads.
PASS (clock explains it): throughput ratio (4t vs 1t) is within 10% of the clock ratio (4t vs 1t).
FAIL: the throughput drop is more than 10 points larger than the clock drop (something other than clock).
Reported either way. Brain frequency is not measured here.
