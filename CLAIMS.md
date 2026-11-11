# Claims register

Every public statement about CORETEX or Cook Labs AI must appear here with its evidence.
A claim with status "not supported" must not be published.

| # | Claim | Status | Evidence | Reproduce |
|---|---|---|---|---|
| 1 | Compiled integer detector matches its spec on every checked input | Supported | `grid/RESULT.md`; 0 mismatches on 1,026,137 rows | `python -m grid.run_experiments` |
| 2 | A corrupted kernel is detected and the gate refuses to serve | Supported | `grid/RESULT.md` must-fail; `grid/test_interlock.py` | `python -m pytest grid/` |
| 3 | Compiling to integers costs no accuracy on held-out files | Supported (one dataset) | 71.8% compiled vs 70.5% float | `grid/results.json` |
| 4 | The detector catches grid attacks | **Not supported** | 71.8% vs 71.6% majority baseline | `grid/results.json` |
| 5 | Kernel decision time p50 | Supported, kernel only, 2-vCPU | 20 ns (1 tree) to 4.85 µs (64 trees) | `grid/results.json` |
| 6 | End-to-end latency is nanoseconds | **Not supported** | Never measured | none |
| 7 | Gate proven in Coq, extracted to OCaml, byte-matched | **Not supported** | No `.v` or `.ml` files; `PAPER.md` line 650 says no machine-checked proof exists | none |
| 8 | Real Modbus captures analysed; attacks caught that signatures miss | **Not supported** | No Modbus data in the repo | none |
| 9 | Decisions are hash-chained and signed | **Not supported** | No code | none |
| 10 | Command-level trip checker blocks attacks | **Not supported** | Fault-signature rule: 13.3% fault vs 13.5% attack; v2: no K separates | `grid/trip_checker.py`, `grid/checker_v2.py` |
| 11 | Fault data and attack trips are distinguishable with PMU thresholds | **Not supported** | Same as row 10 | same |
| 12 | 95.4% accuracy on CIFAR-10 | **Not supported** | The 95.4% is the digits dataset (H12); CIFAR-10 run failed | `MEASUREMENTS_BITS_ACCURACY.md` |
| 13 | Korean and Chinese AI-security trends | Supported (sourced) | `research/RESEARCH_NOTES_2026-11.md` | links in file |
