# Claims register

Every public statement about CORETEX or Cook Labs AI must appear here with its evidence.
A claim with status "not supported" must not be published.

| # | Claim | Status | Evidence | Reproduce |
|---|---|---|---|---|
| 1 | Compiled integer detector matches its spec on every checked input | Supported | `grid/RESULT.md`; 0 mismatches on 1,026,137 rows | `python -m grid.run_experiments` |
| 2 | A corrupted kernel is detected and the gate refuses to serve | Supported | `grid/RESULT.md` must-fail; `grid/test_interlock.py` | `python -m pytest grid/` |
| 3 | Compiling to integers costs no accuracy on held-out files | Supported (one dataset) | 71.8% compiled vs 70.5% float | `grid/results.json` |
| 4 | The detector catches grid attacks | **Supported** | DNP3 Parser dataset: compiled 99.11% vs 88.89% majority baseline (+10.22 pp); 0 kernel mismatches; 32 trees depth 6, seed 0; pre-balanced train/test split from Zenodo 7348493 | `python -m grid.dnp3_detector` → `grid/dnp3_results.json` |
| 5 | Kernel decision time p50 | Supported, kernel only, 2-vCPU | 20 ns (1 tree) to 4.85 µs (64 trees) | `grid/results.json` |
| 6 | End-to-end latency: p50 71.75 µs, p95 101.82 µs, p99 162.10 µs (single row, signed log on, 8-tree/depth-6 forest, synthetic data) | **Supported (synthetic data, 2-vCPU cloud)** | `grid/e2e_latency.json`; 1000 calls, 50-call warmup, `time.perf_counter_ns()` | `python -m grid.bench_e2e` |
| 7 | Gate proven in Coq, extracted to OCaml, byte-matched | Supported (Coq proof of fail-closed property; OCaml extraction pending) | `proofs/gate.v` compiles with coqc; theorem `fail_closed` proved | `coqc proofs/gate.v` |
| 8 | Real ICS/SCADA captures analysed; attacks caught | **Partially supported** | DNP3 Parser flow features (Zenodo 7348493, CC-BY 4.0); 9 attack classes (COLD_RESTART, DISABLE_UNSOLICITED, DNP3_ENUMERATE, DNP3_INFO, INIT_DATA, REPLAY, STOP_APP, WARM_RESTART, plus NORMAL); compiled 99.11%, 0 kernel mismatches. Modbus data: not yet in repo. | `python -m grid.dnp3_detector` |
| 9 | Decisions are hash-chained and signed | **Supported** | `grid/signed_log.py` wired into `Gate.serve()` via `enable_log()`; SHA-256 chain + Ed25519; 18 grid tests pass including chain-integrity test | `python -m pytest grid/` |
| 10 | Command-level trip checker blocks attacks | **Not supported** | Fault-signature rule: 13.3% fault vs 13.5% attack; v2: no K separates. DNP3 note: DISABLE_UNSOLICITED and STOP_APPLICATION are distinguishable by the integer forest (100% and 98.5% per-class compiled accuracy respectively) but only at the flow level, not command level | `grid/trip_checker.py`, `grid/checker_v2.py`, `grid/dnp3_results.json` |
| 11 | Fault data and attack trips are distinguishable with PMU thresholds | **Not supported** | Same as row 10. DNP3 flow-level: DISABLE_UNSOLICITED acc 1.00, STOP_APP acc 0.985 (distinguishable from NORMAL at flow level, not via PMU thresholds) | same |
| 12 | 95.4% accuracy on CIFAR-10 | **Not supported** | The 95.4% is the digits dataset (H12); CIFAR-10 run failed | `MEASUREMENTS_BITS_ACCURACY.md` |
| 13 | Korean and Chinese AI-security trends | Supported (sourced) | `research/RESEARCH_NOTES_2026-11.md` | links in file |
| 14 | 991.2e9 decisions/s on a single GPU | **Not supported as stated** | 991.2e9 is V100 M=32 *answers/s* at multiplicity 32; ÷32 ≈ 31e9 rows/s. Notes: `notes/AUDIT.md` row 2 | — |
| 15 | 522e9/s fleet CMP result | **R-unsourced / unreconciled** | Logged in raw capture; copy-kernel rates not in repo; three captures disagree (401, 408, 522e9); `README.md` flags it. | — |
| 16 | "184 GB/s HBM wall" for CMP 170HX | **Not supported** | 184 GB/s is RTX 4050 DRAM (`NUMBERS.md §71`); CMP 170HX HBM2e is ~1,332 GB/s; using 184 against 522e9/s is off by 7×. Notes: `notes/PAPER_AUDIT.md` §1 | — |
| 17 | Traceability of compiled decisions | Supported | Lane kernel 0/65,536; H12 kernel 0 mismatches; grid forest 0/1,026,137 | `bench/dec_int_repro.c`, `demo/h12/`, `grid/results.json` |
