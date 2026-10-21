# Pre-registration H9: cache residency of decision tables (2026-10-21)

Question: how does the speed of a table lookup change as the table moves from L1 to L2 to L3 to DRAM?
This measures memory hierarchy on this CPU. It makes no claim about brain frequencies, neural
oscillations, or consciousness. Brain-frequency data is not in this repo (see demo/celegans/DATA_AUDIT.md).

Method: random-index lookups into a u8 table of size S, S in {4 KiB, 32 KiB, 512 KiB, 8 MiB, 128 MiB}.
Index stream is a fixed-seed LCG, identical across sizes. Each run: 2^27 lookups, 5 repetitions, report median.
Baseline: sequential read of the same byte count (streaming bandwidth).
Hardware state recorded: lscpu, cache sizes, governor if readable, and load average before each run.

PASS: the median lookup rate drops monotonically across the cache-size boundaries that the lscpu sizes predict
(each step at a size above a level's capacity is slower than the step below it), AND the sequential baseline
is within 20% of the lookup rate at the 4 KiB size (confirms the harness measures the cache, not the loop).
FAIL: otherwise. Failures are logged as failures.

Correctness guard: each lookup's checksum must equal a reference computed by a second, independent loop, or the run aborts.
