"""Modbus Intrusion Detection — synthetic benchmark.

No publicly downloadable labelled Modbus pcap/CSV dataset with CC-compatible
licensing was found at the time of writing (2026-11-22).  The Zenodo search
("modbus ICS SCADA attack", "modbus intrusion detection") returned only PDFs;
the Morris/ORNL ICS datasets require manual request.

This module therefore generates a **synthetic** Modbus-style feature table,
injects realistic attack patterns, and evaluates the IntForest + CompiledKernel
+ Gate pipeline — the same pipeline used by grid/dnp3_detector.py.

Synthetic features (chosen to reflect the Modbus application layer):
  function_code     — Modbus FC 1-23 (uint)
  data_length       — payload bytes 0-252 (uint)
  response_time_ms  — round-trip ms, float, log-normal
  error_flag        — 0 normal, 1 exception response
  retry_count       — 0-5 (uint)
  register_address  — 0x0000-0xFFFF (uint)
  quantity          — coils/registers in one request, 1-2000

Attack patterns injected (binary label: 0=normal, 1=attack):
  A1  FC=5 (Write Single Coil) targeting register_address > 0xE000
      — control-plane coil writes to uncommonly high addresses
  A2  FC=15 (Write Multiple Coils) with quantity > 1800
      — abnormal bulk write
  A3  error_flag=1 AND retry_count >= 4
      — persistent error storms (reconnaissance / fuzzing pattern)
  A4  FC=1 (Read Coil) with response_time_ms > 500
      — anomalous latency on simple reads (possible replay / injection)

Results are saved to grid/modbus_synthetic_results.json.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from sklearn.metrics import accuracy_score

RESULTS_PATH = Path(__file__).parent / "modbus_synthetic_results.json"

# Pipeline params (same as dnp3_detector.py)
N_TREES    = 32
MAX_DEPTH  = 6
SEED       = 0
MIN_MARGIN = 2

RNG_SEED   = 42
N_TRAIN    = 20_000
N_TEST     = 5_000


# ---------------------------------------------------------------------------
# Synthetic data generation
# ---------------------------------------------------------------------------

def _make_normal(rng: np.random.Generator, n: int) -> np.ndarray:
    """Generate n normal Modbus rows as float64 columns."""
    fc   = rng.integers(1, 24, size=n)                        # FC 1-23
    dlen = rng.integers(0, 253, size=n)                       # 0-252 bytes
    rt   = rng.lognormal(mean=2.5, sigma=0.4, size=n)         # ~12 ms typical
    err  = (rng.random(size=n) < 0.02).astype(int)              # 2% error rate
    rety = rng.integers(0, 3, size=n)                          # 0-2 retries
    addr = rng.integers(0, 0x8000, size=n)                     # low half normal
    qty  = rng.integers(1, 201, size=n)                        # 1-200 qty
    return np.column_stack([fc, dlen, rt, err, rety, addr, qty]).astype(np.float64)


def _inject_attacks(rng: np.random.Generator, X: np.ndarray) -> np.ndarray:
    """Return a y array (0=normal,1=attack) based on attack rules applied to X."""
    fc, dlen, rt, err, rety, addr, qty = (X[:, i] for i in range(7))

    a1 = (fc == 5)  & (addr > 0xE000)
    a2 = (fc == 15) & (qty > 1800)
    a3 = (err == 1) & (rety >= 4)
    a4 = (fc == 1)  & (rt > 500)

    return (a1 | a2 | a3 | a4).astype(np.int32)


def make_dataset(rng: np.random.Generator, n: int) -> tuple[np.ndarray, np.ndarray]:
    """Return (X float64 [n×7], y int32 [n]).

    Attack fraction is shaped to roughly 20% by boosting a few attack-pattern rows.
    """
    # Base normal rows
    X_norm = _make_normal(rng, n)

    # Create dedicated attack rows that *will* fire patterns
    n_atk = max(1, n // 4)
    X_atk = _make_normal(rng, n_atk)
    # Randomly assign each attack row to one of the four patterns
    pat = rng.integers(0, 4, size=n_atk)
    X_atk[pat == 0, 0] = 5;    X_atk[pat == 0, 5] = rng.integers(0xE001, 0x10000, size=(pat == 0).sum())
    X_atk[pat == 1, 0] = 15;   X_atk[pat == 1, 6] = rng.integers(1801, 2001, size=(pat == 1).sum())
    X_atk[pat == 2, 3] = 1;    X_atk[pat == 2, 4] = rng.integers(4, 6, size=(pat == 2).sum())
    X_atk[pat == 3, 0] = 1;    X_atk[pat == 3, 2] = rng.uniform(501, 2000, size=(pat == 3).sum())

    X_all = np.vstack([X_norm, X_atk])
    y_all = _inject_attacks(rng, X_all)

    # Shuffle
    idx = rng.permutation(len(X_all))
    return X_all[idx], y_all[idx]


# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------

def run() -> dict:
    rng = np.random.default_rng(RNG_SEED)

    print("Generating synthetic Modbus dataset …")
    X_tr, y_tr = make_dataset(rng, N_TRAIN)
    X_te, y_te = make_dataset(rng, N_TEST)
    n_features = X_tr.shape[1]
    print(f"  train: {X_tr.shape}, attack fraction {y_tr.mean():.3f}")
    print(f"  test:  {X_te.shape}, attack fraction {y_te.mean():.3f}")

    majority_class = int(np.bincount(y_te).argmax())
    baseline_acc   = float((y_te == majority_class).mean())
    print(f"Majority baseline (class {majority_class}): {baseline_acc:.4f}")

    from grid.interlock import Quantizer, train_int_forest, spec_votes, decide_from_votes
    from grid.interlock import render_c, CompiledKernel, Gate, count_mismatches

    print("Fitting quantiser …")
    quant = Quantizer.fit(X_tr)
    X_tr_int = quant.transform(X_tr)
    X_te_int  = quant.transform(X_te)

    print(f"Training IntForest ({N_TREES} trees, depth {MAX_DEPTH}) …")
    forest = train_int_forest(X_tr_int, y_tr, n_classes=2,
                               n_trees=N_TREES, max_depth=MAX_DEPTH, seed=SEED)

    print("Evaluating spec (float) on test …")
    votes_te          = spec_votes(forest, X_te_int)
    spec_pred, _      = decide_from_votes(votes_te)
    spec_acc          = float(accuracy_score(y_te, spec_pred))
    print(f"  Spec accuracy: {spec_acc:.4f}")

    print("Compiling C kernel …")
    c_src  = render_c(forest, n_features=n_features)
    kernel = CompiledKernel(c_src, n_features=n_features, n_classes=2)

    print("Verifying kernel vs spec on training data …")
    mismatches = count_mismatches(kernel, forest, X_tr_int)
    print(f"  Mismatches: {mismatches}")

    print("Evaluating compiled kernel on test …")
    compiled_pred, _ = kernel.decide(X_te_int)
    compiled_acc      = float(accuracy_score(y_te, compiled_pred))
    print(f"  Compiled accuracy: {compiled_acc:.4f}")

    print("Evaluating gate …")
    gate = Gate(kernel=kernel, quantizer=quant, min_margin=MIN_MARGIN, verified=(mismatches == 0))
    gate_verdict, served_mask = gate.serve(X_te)
    n_served = int(served_mask.sum())
    import math
    gate_acc = float(accuracy_score(y_te[served_mask], gate_verdict[served_mask])) \
               if n_served > 0 else float("nan")
    print(f"  Served {n_served}/{len(y_te)} rows; gate accuracy on served: {gate_acc:.4f}")

    results = {
        "dataset":               "SYNTHETIC — no CC-licensed Modbus attack CSV found (2026-11-22)",
        "real_data_note":        (
            "Searched Zenodo for 'Modbus ICS SCADA attack' and "
            "'modbus intrusion detection'; only PDFs returned. "
            "Morris/ORNL ICS datasets require manual request. "
            "This benchmark uses synthetic Modbus-style features with "
            "four injected attack patterns (see module docstring)."
        ),
        "features":              ["function_code", "data_length", "response_time_ms",
                                  "error_flag", "retry_count", "register_address", "quantity"],
        "attack_patterns":       [
            "FC=5 + register_address>0xE000",
            "FC=15 + quantity>1800",
            "error_flag=1 + retry_count>=4",
            "FC=1 + response_time_ms>500",
        ],
        "n_train":               N_TRAIN,
        "n_test":                N_TEST,
        "n_features":            n_features,
        "n_trees":               N_TREES,
        "max_depth":             MAX_DEPTH,
        "seed":                  SEED,
        "rng_seed":              RNG_SEED,
        "train_attack_fraction": round(float(y_tr.mean()), 4),
        "test_attack_fraction":  round(float(y_te.mean()), 4),
        "majority_baseline_acc": round(baseline_acc, 4),
        "spec_acc":              round(spec_acc, 4),
        "compiled_acc":          round(compiled_acc, 4),
        "beats_baseline_by":     round(compiled_acc - baseline_acc, 4),
        "beats_baseline_by_2pct": bool(compiled_acc - baseline_acc > 0.02),
        "kernel_mismatches_on_train": mismatches,
        "gate_min_margin":       MIN_MARGIN,
        "gate_n_served":         n_served,
        "gate_served_pct":       round(n_served / len(y_te), 4),
        "gate_acc_on_served":    None if math.isnan(gate_acc) else round(gate_acc, 4),
    }

    RESULTS_PATH.write_text(json.dumps(results, indent=2))
    print(f"\nResults saved to {RESULTS_PATH}")
    return results


if __name__ == "__main__":
    r = run()
    print("\n=== SUMMARY ===")
    print(f"Compiled accuracy : {r['compiled_acc']:.4f}")
    print(f"Majority baseline : {r['majority_baseline_acc']:.4f}")
    print(f"Beats baseline by : {r['beats_baseline_by']:+.4f}")
    print(f"Kernel mismatches : {r['kernel_mismatches_on_train']}")
