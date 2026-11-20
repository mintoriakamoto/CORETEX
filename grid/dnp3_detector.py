"""DNP3 Intrusion Detection using the IntForest + CompiledKernel + Gate pipeline.

Dataset: Zenodo 7348493, DNP3 Intrusion Detection Dataset (CC-BY 4.0)
Training / testing files: Training_Testing_Balanced_CSV_Files/Custom_DNP3_Parser/

Label mapping: NORMAL=0 (benign), all 8 attack classes=1 (attack). Binary classification.

Splits: Pre-split balanced CSVs from the dataset are used as-is (no row shuffle).
This avoids flow-level leakage across the train/test boundary.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score

# Adjust this path if the extracted dataset lives elsewhere
DATASET_DIR = Path(
    "/tmp/dnp3_data/extracted/Training_Testing_Balanced_CSV_Files/Custom_DNP3_Parser"
)
TRAIN_CSV = DATASET_DIR / "Custom_DNP3_Parser_Training_Balanced.csv"
TEST_CSV  = DATASET_DIR / "Custom_DNP3_Parser_Testing_Balanced.csv"

RESULTS_PATH = Path(__file__).parent / "dnp3_results.json"

# Pipeline params
N_TREES   = 32
MAX_DEPTH = 6
SEED      = 0
MIN_MARGIN = 2

# Columns to drop before modelling (IDs, metadata, timestamps, the label itself)
_DROP_COLS = {
    "Unnamed: 0.1", "Unnamed: 0", "flow ID",
    "source IP", "destination IP",
    "source port", "destination port",
    "protocol", "date",
    "frameSrc", "frameDst",
    "firstPacketDIR",
    "Label",
}


def load_csv(path: Path) -> tuple[np.ndarray, np.ndarray, list[str]]:
    """Return (X float64, y int32, feature_names). Strips column-name whitespace."""
    df = pd.read_csv(path)
    df.columns = df.columns.str.strip()
    y = (df["Label"] != "NORMAL").astype(np.int32).values

    keep = [c for c in df.columns if c not in _DROP_COLS]
    X = df[keep].copy()

    # Encode categorical columns as integers
    for col in X.select_dtypes(include="object").columns:
        X[col] = pd.Categorical(X[col]).codes

    X = X.apply(pd.to_numeric, errors="coerce")
    X = X.replace([np.inf, -np.inf], np.nan)
    # Fill NaN with column median
    X = X.fillna(X.median())
    return X.values.astype(np.float64), y, list(X.columns)


def run() -> dict:
    # ---------------------------------------------------------------- load
    print("Loading CSVs …")
    X_tr, y_tr, feat_names = load_csv(TRAIN_CSV)
    X_te, y_te, _          = load_csv(TEST_CSV)
    n_features = X_tr.shape[1]
    print(f"  train: {X_tr.shape}, attack fraction {y_tr.mean():.3f}")
    print(f"  test:  {X_te.shape}, attack fraction {y_te.mean():.3f}")

    # ---------------------------------------------------------------- majority baseline
    majority_class = int(np.bincount(y_te).argmax())
    baseline_acc   = float((y_te == majority_class).mean())
    print(f"Majority baseline (class {majority_class}): {baseline_acc:.4f}")

    # ---------------------------------------------------------------- quantise
    from grid.interlock import Quantizer, train_int_forest, spec_votes, decide_from_votes
    from grid.interlock import render_c, CompiledKernel, Gate, count_mismatches

    print("Fitting quantiser …")
    quant = Quantizer.fit(X_tr)
    X_tr_int = quant.transform(X_tr)
    X_te_int  = quant.transform(X_te)

    # ---------------------------------------------------------------- train integer forest
    print(f"Training IntForest ({N_TREES} trees, depth {MAX_DEPTH}) …")
    forest = train_int_forest(X_tr_int, y_tr, n_classes=2,
                               n_trees=N_TREES, max_depth=MAX_DEPTH, seed=SEED)

    # ---------------------------------------------------------------- spec accuracy (float-side)
    print("Evaluating spec (float) on test …")
    votes_te   = spec_votes(forest, X_te_int)
    spec_pred, spec_margin = decide_from_votes(votes_te)
    spec_acc   = float(accuracy_score(y_te, spec_pred))
    print(f"  Spec accuracy: {spec_acc:.4f}")

    # ---------------------------------------------------------------- compile
    print("Compiling C kernel …")
    c_src  = render_c(forest, n_features=n_features)
    kernel = CompiledKernel(c_src, n_features=n_features, n_classes=2)

    # ---------------------------------------------------------------- verify
    print("Verifying kernel vs spec on training data …")
    mismatches = count_mismatches(kernel, forest, X_tr_int)
    print(f"  Mismatches: {mismatches}")

    # ---------------------------------------------------------------- compiled accuracy
    print("Evaluating compiled kernel on test …")
    compiled_pred, compiled_votes = kernel.decide(X_te_int)
    compiled_acc = float(accuracy_score(y_te, compiled_pred))
    print(f"  Compiled accuracy: {compiled_acc:.4f}")

    # ---------------------------------------------------------------- gate: in-range + margin
    print("Evaluating gate (in-range + margin filter) …")
    gate = Gate(kernel=kernel, quantizer=quant, min_margin=MIN_MARGIN, verified=(mismatches == 0))
    gate_verdict, served_mask = gate.serve(X_te)
    n_served  = int(served_mask.sum())
    gate_acc  = float(accuracy_score(y_te[served_mask], gate_verdict[served_mask])) \
                if n_served > 0 else float("nan")
    print(f"  Served {n_served}/{len(y_te)} rows; gate accuracy on served: {gate_acc:.4f}")

    # ---------------------------------------------------------------- attack class breakdown
    # Load raw test CSV for per-class breakdown
    df_te = pd.read_csv(TEST_CSV)
    df_te.columns = df_te.columns.str.strip()
    per_class: dict[str, dict] = {}
    for label in sorted(df_te["Label"].unique()):
        mask  = (df_te["Label"] == label).values
        if mask.sum() == 0:
            continue
        preds = compiled_pred[mask]
        truth = y_te[mask]
        acc   = float(accuracy_score(truth, preds))
        per_class[label] = {"n": int(mask.sum()), "accuracy": round(acc, 4)}
    print("Per-class compiled accuracy:", per_class)

    # ---------------------------------------------------------------- DISABLE_UNSOLICITED / STOP_APP
    disable_acc = per_class.get("DISABLE_UNSOLICITED", {}).get("accuracy", None)
    stop_acc    = per_class.get("STOP_APP",             {}).get("accuracy", None)

    # ---------------------------------------------------------------- assemble results
    results = {
        "dataset":          "Zenodo 7348493 — DNP3 Intrusion Detection Dataset (CC-BY 4.0)",
        "split":            "pre-balanced train/test CSVs from dataset; no row shuffle",
        "n_train":          int(len(y_tr)),
        "n_test":           int(len(y_te)),
        "n_features":       n_features,
        "n_trees":          N_TREES,
        "max_depth":        MAX_DEPTH,
        "seed":             SEED,
        "majority_baseline_acc": round(baseline_acc, 4),
        "spec_acc":         round(spec_acc, 4),
        "compiled_acc":     round(compiled_acc, 4),
        "beats_baseline_by": round(compiled_acc - baseline_acc, 4),
        "beats_baseline_by_2pct": bool(compiled_acc - baseline_acc > 0.02),
        "kernel_mismatches_on_train": mismatches,
        "gate_min_margin":  MIN_MARGIN,
        "gate_n_served":    n_served,
        "gate_served_pct":  round(n_served / len(y_te), 4),
        "gate_acc_on_served": None if np.isnan(gate_acc) else round(gate_acc, 4),
        "per_class_compiled_acc": per_class,
        "DISABLE_UNSOLICITED_acc": disable_acc,
        "STOP_APP_acc":            stop_acc,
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
    print(f"DISABLE_UNSOLICITED acc: {r['DISABLE_UNSOLICITED_acc']}")
    print(f"STOP_APP acc           : {r['STOP_APP_acc']}")
