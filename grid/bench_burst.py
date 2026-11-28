"""
bench_burst.py — burst/sustained-load latency benchmark for Gate.serve().

Extends bench_e2e.py to cover:
  1. Sustained-throughput scenarios: 1, 10, 100, 500, 1000 rows/sec
     (simulated by sleeping between calls to match the target rate)
     500 calls per rate; measure p50/p95/p99 latency.
  2. True batch mode: submit 10, 50, 100 rows in one Gate.serve() call;
     measure total time and per-row time.

Same model setup as bench_e2e.py (same seed/shape so results are comparable):
  2000 rows, 6 features, 8 trees, depth 6, seed 0.

Outputs:
  grid/burst_latency.json — structured results

Pass/fail threshold: p99 < 500 µs at every sustained rate.
"""

import json
import os
import time

import numpy as np
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    NoEncryption,
    PrivateFormat,
)

from grid import interlock as il

# ── constants ────────────────────────────────────────────────────────────────
N_FEATURES = 6
N_ROWS = 2000
N_TREES = 8
MAX_DEPTH = 6
N_BENCH = 500          # calls per sustained-rate scenario
PASS_THRESHOLD_US = 500.0   # p99 must stay below this

# ── build training data (same as bench_e2e) ──────────────────────────────────
rng = np.random.default_rng(1)
x = rng.normal(size=(N_ROWS, N_FEATURES))
y = ((x[:, 0] + 0.5 * x[:, 3]) > 0.2).astype(np.int32)

quant = il.Quantizer.fit(x)
x_int = quant.transform(x)
forest = il.train_int_forest(x_int, y, 2, n_trees=N_TREES, max_depth=MAX_DEPTH, seed=0)
kernel = il.CompiledKernel(il.render_c(forest, N_FEATURES), N_FEATURES, 2)
gate = il.Gate(kernel, quant, min_margin=0)

# verify kernel
mismatches = gate.verify(forest, x_int)
assert mismatches == 0, f"kernel verification failed: {mismatches} mismatches"
print(f"Kernel verified: {mismatches} mismatches")

# enable signed log (same as bench_e2e)
priv = Ed25519PrivateKey.generate()
priv_bytes = priv.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
gate.enable_log(priv_bytes)
print("Signed log enabled")

# warmup
for i in range(50):
    gate.serve(x[i : i + 1])
print("Warmup done (50 calls)\n")

# ── 1. Sustained-rate scenarios ───────────────────────────────────────────────
# We sleep between calls to simulate the target inter-arrival rate.
# The sleep itself is not counted; we measure only the serve() wall time.
# At high rates (≥100/s) the sleep interval falls below OS scheduler
# resolution; we still measure per-call latency accurately.

RATES = [1, 10, 100, 500, 1000]  # rows/sec

rate_results = {}
for rate in RATES:
    interval_s = 1.0 / rate  # target inter-call gap
    latencies_ns = []

    print(f"Rate {rate:5d} rows/s  (inter-call sleep ~{interval_s*1e6:.0f} µs) …", end=" ", flush=True)

    for i in range(N_BENCH):
        idx = i % N_ROWS
        t0 = time.perf_counter_ns()
        gate.serve(x[idx : idx + 1])
        t1 = time.perf_counter_ns()
        latencies_ns.append(t1 - t0)

        # sleep for the remaining inter-call interval (best-effort)
        elapsed = (t1 - t0) / 1e9
        remaining = interval_s - elapsed
        if remaining > 0.0005:  # only bother if > 0.5 ms
            time.sleep(remaining)

    arr = np.array(latencies_ns)
    p50 = float(np.percentile(arr, 50)) / 1000.0
    p95 = float(np.percentile(arr, 95)) / 1000.0
    p99 = float(np.percentile(arr, 99)) / 1000.0
    within = p99 < PASS_THRESHOLD_US

    print(f"p50={p50:.1f}µs  p95={p95:.1f}µs  p99={p99:.1f}µs  {'PASS' if within else 'FAIL'} (<{PASS_THRESHOLD_US:.0f}µs)")

    rate_results[rate] = {
        "n_calls": N_BENCH,
        "p50_us": round(p50, 2),
        "p95_us": round(p95, 2),
        "p99_us": round(p99, 2),
        "within_500us_p99": within,
    }

# ── 2. True batch mode ────────────────────────────────────────────────────────
# Submit multiple rows in a single Gate.serve() call and measure
# total time and per-row time.  We repeat each batch size N_BENCH times
# and report p50/p95/p99 of total time per batch.

BATCH_SIZES = [10, 50, 100]

print()
batch_results = {}
for bs in BATCH_SIZES:
    total_ns_list = []
    print(f"Batch size {bs:4d} rows …", end=" ", flush=True)

    for i in range(N_BENCH):
        start_idx = (i * bs) % (N_ROWS - bs)
        rows = x[start_idx : start_idx + bs]

        t0 = time.perf_counter_ns()
        gate.serve(rows)
        t1 = time.perf_counter_ns()
        total_ns_list.append(t1 - t0)

    arr = np.array(total_ns_list)
    p50_total = float(np.percentile(arr, 50)) / 1000.0
    p95_total = float(np.percentile(arr, 95)) / 1000.0
    p99_total = float(np.percentile(arr, 99)) / 1000.0
    p50_per_row = p50_total / bs

    print(f"total p50={p50_total:.1f}µs  p99={p99_total:.1f}µs  per-row p50={p50_per_row:.2f}µs")

    batch_results[bs] = {
        "n_calls": N_BENCH,
        "batch_size_rows": bs,
        "total_p50_us": round(p50_total, 2),
        "total_p95_us": round(p95_total, 2),
        "total_p99_us": round(p99_total, 2),
        "per_row_p50_us": round(p50_per_row, 2),
    }

# ── 3. Write results ──────────────────────────────────────────────────────────
result = {
    "description": (
        "Burst/sustained-load latency benchmark for Gate.serve(). "
        "Same model as bench_e2e.py (8 trees, depth 6, 6 features, seed 0). "
        "Signed log enabled. 2-vCPU cloud instance."
    ),
    "setup": {
        "n_rows_dataset": N_ROWS,
        "n_features": N_FEATURES,
        "n_trees": N_TREES,
        "max_depth": MAX_DEPTH,
        "n_bench_calls_per_rate": N_BENCH,
        "warmup_calls": 50,
        "pass_threshold_p99_us": PASS_THRESHOLD_US,
    },
    "sustained_rates": {
        str(k): v for k, v in rate_results.items()
    },
    "batch_mode": {
        str(k): v for k, v in batch_results.items()
    },
}

out_path = os.path.join(os.path.dirname(__file__), "burst_latency.json")
with open(out_path, "w") as f:
    json.dump(result, f, indent=2)
print(f"\nResults written to {out_path}")

# ── 4. Summary ────────────────────────────────────────────────────────────────
all_pass = all(v["within_500us_p99"] for v in rate_results.values())
print(f"\nOverall p99 < {PASS_THRESHOLD_US:.0f} µs across all rates: {'PASS' if all_pass else 'FAIL'}")
