"""
bench_e2e.py — measure end-to-end latency of Gate.serve() on synthetic data.

Same training setup as grid/test_interlock.py fixture:
  2000 rows, 6 features, 8 trees, depth 6, seed 0.

Steps:
  1. Train Gate on synthetic data
  2. Verify the kernel (must pass)
  3. Enable the signed log
  4. Time 1000 individual calls to gate.serve(x[i:i+1])
  5. Report p50/p95/p99 in microseconds
  6. Write results to grid/e2e_latency.json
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

N_FEATURES = 6
N_ROWS = 2000
N_TREES = 8
MAX_DEPTH = 6
N_BENCH = 1000

# ── 1. Build training data ────────────────────────────────────────────────────
rng = np.random.default_rng(1)
x = rng.normal(size=(N_ROWS, N_FEATURES))
y = ((x[:, 0] + 0.5 * x[:, 3]) > 0.2).astype(np.int32)

quant = il.Quantizer.fit(x)
x_int = quant.transform(x)
forest = il.train_int_forest(x_int, y, 2, n_trees=N_TREES, max_depth=MAX_DEPTH, seed=0)
kernel = il.CompiledKernel(il.render_c(forest, N_FEATURES), N_FEATURES, 2)

gate = il.Gate(kernel, quant, min_margin=0)

# ── 2. Verify the kernel ──────────────────────────────────────────────────────
mismatches = gate.verify(forest, x_int)
assert mismatches == 0, f"kernel verification failed: {mismatches} mismatches"
print(f"Kernel verified: {mismatches} mismatches")

# ── 3. Enable signed log ──────────────────────────────────────────────────────
priv = Ed25519PrivateKey.generate()
priv_bytes = priv.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
gate.enable_log(priv_bytes)
print("Signed log enabled")

# ── 4. Warm up (not timed) ────────────────────────────────────────────────────
for i in range(50):
    gate.serve(x[i : i + 1])

# ── 5. Timed benchmark ───────────────────────────────────────────────────────
latencies_ns = []
for i in range(N_BENCH):
    idx = i % N_ROWS
    t0 = time.perf_counter_ns()
    gate.serve(x[idx : idx + 1])
    t1 = time.perf_counter_ns()
    latencies_ns.append(t1 - t0)

latencies_ns_arr = np.array(latencies_ns)
p50_us = float(np.percentile(latencies_ns_arr, 50)) / 1000.0
p95_us = float(np.percentile(latencies_ns_arr, 95)) / 1000.0
p99_us = float(np.percentile(latencies_ns_arr, 99)) / 1000.0
mean_us = float(np.mean(latencies_ns_arr)) / 1000.0
min_us = float(np.min(latencies_ns_arr)) / 1000.0
max_us = float(np.max(latencies_ns_arr)) / 1000.0

print(f"\nEnd-to-end latency over {N_BENCH} single-row serve() calls:")
print(f"  p50 = {p50_us:.2f} µs")
print(f"  p95 = {p95_us:.2f} µs")
print(f"  p99 = {p99_us:.2f} µs")
print(f"  mean = {mean_us:.2f} µs  min = {min_us:.2f} µs  max = {max_us:.2f} µs")

# ── 6. Write results ──────────────────────────────────────────────────────────
result = {
    "description": "End-to-end Gate.serve() latency, single row, signed log enabled",
    "setup": {
        "n_rows": N_ROWS,
        "n_features": N_FEATURES,
        "n_trees": N_TREES,
        "max_depth": MAX_DEPTH,
        "n_bench_calls": N_BENCH,
        "warmup_calls": 50,
    },
    "latency_us": {
        "p50": round(p50_us, 2),
        "p95": round(p95_us, 2),
        "p99": round(p99_us, 2),
        "mean": round(mean_us, 2),
        "min": round(min_us, 2),
        "max": round(max_us, 2),
    },
}

out_path = os.path.join(os.path.dirname(__file__), "e2e_latency.json")
with open(out_path, "w") as f:
    json.dump(result, f, indent=2)
print(f"\nResults written to {out_path}")
