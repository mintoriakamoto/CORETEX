"""5-fold stratified cross-validation for the DNP3 IntForest + CompiledKernel + Gate pipeline.

Dataset: Zenodo 7348493, DNP3 Intrusion Detection Dataset (CC-BY 4.0)
Uses the FULL dataset (train + test CSVs concatenated) with StratifiedKFold(5, shuffle=True, random_state=42).
Label: NORMAL=0, all 8 attack classes=1 (binary classification).

Pipeline per fold: Quantizer.fit(X_tr) → IntForest(32 trees, depth 6, seed 0)
                   → render_c → CompiledKernel → Gate(min_margin=2).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score
from sklearn.model_selection import StratifiedKFold

DATASET_DIR = Path(
    "/tmp/dnp3_data/extracted/Training_Testing_Balanced_CSV_Files/Custom_DNP3_Parser"
)
TRAIN_CSV = DATASET_DIR / "Custom_DNP3_Parser_Training_Balanced.csv"
TEST_CSV  = DATASET_DIR / "Custom_DNP3_Parser_Testing_Balanced.csv"

RESULTS_PATH = Path(__file__).parent / "dnp3_cv_results.json"

N_TREES    = 32
MAX_DEPTH  = 6
SEED       = 0
MIN_MARGIN = 2

_DROP_COLS = {
    "Unnamed: 0.1", "Unnamed: 0", "flow ID",
    "source IP", "destination IP",
    "source port", "destination port",
    "protocol", "date",
    "frameSrc", "frameDst",
    "firstPacketDIR",
    "Label",
}


def load_full_dataset() -> tuple[np.ndarray, np.ndarray, list[str]]:
    """Load and concatenate train + test CSVs; return (X, y, feature_names)."""
    frames = []
    for path in (TRAIN_CSV, TEST_CSV):
        df = pd.read_csv(path)
        df.columns = df.columns.str.strip()
        frames.append(df)
    full = pd.concat(frames, ignore_index=True)

    y = (full["Label"] != "NORMAL").astype(np.int32).values
    keep = [c for c in full.columns if c not in _DROP_COLS]
    X = full[keep].copy()

    for col in X.select_dtypes(include="object").columns:
        X[col] = pd.Categorical(X[col]).codes

    X = X.apply(pd.to_numeric, errors="coerce")
    X = X.replace([np.inf, -np.inf], np.nan)
    X = X.fillna(X.median())
    return X.values.astype(np.float64), y, list(X.columns)


def run_fold(
    X_tr: np.ndarray,
    y_tr: np.ndarray,
    X_te: np.ndarray,
    y_te: np.ndarray,
    fold_idx: int,
) -> dict:
    from grid.interlock import Quantizer, train_int_forest, spec_votes, decide_from_votes
    from grid.interlock import render_c, CompiledKernel, Gate, count_mismatches

    n_features = X_tr.shape[1]

    # majority baseline on this fold's test set
    majority_class = int(np.bincount(y_te).argmax())
    majority_acc   = float((y_te == majority_class).mean())

    quant     = Quantizer.fit(X_tr)
    X_tr_int  = quant.transform(X_tr)
    X_te_int  = quant.transform(X_te)

    forest = train_int_forest(
        X_tr_int, y_tr, n_classes=2,
        n_trees=N_TREES, max_depth=MAX_DEPTH, seed=SEED,
    )

    c_src  = render_c(forest, n_features=n_features)
    kernel = CompiledKernel(c_src, n_features=n_features, n_classes=2)

    compiled_pred, _ = kernel.decide(X_te_int)
    compiled_acc     = float(accuracy_score(y_te, compiled_pred))
    delta            = round(compiled_acc - majority_acc, 4)

    mismatches = count_mismatches(kernel, forest, X_tr_int)

    print(
        f"  Fold {fold_idx+1}: compiled {compiled_acc:.4f} "
        f"| majority {majority_acc:.4f} | delta {delta:+.4f} "
        f"| mismatches {mismatches}"
    )
    return {
        "fold": fold_idx + 1,
        "n_train":        int(len(y_tr)),
        "n_test":         int(len(y_te)),
        "compiled_acc":   round(compiled_acc, 4),
        "majority_acc":   round(majority_acc, 4),
        "delta":          delta,
        "mismatches":     mismatches,
    }


def run() -> dict:
    print("Loading full dataset …")
    X, y, feat_names = load_full_dataset()
    print(f"  Total rows: {X.shape[0]}, features: {X.shape[1]}, attack fraction: {y.mean():.3f}")

    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    fold_results = []

    print("Running 5-fold CV …")
    for fold_idx, (tr_idx, te_idx) in enumerate(skf.split(X, y)):
        result = run_fold(X[tr_idx], y[tr_idx], X[te_idx], y[te_idx], fold_idx)
        fold_results.append(result)

    compiled_accs = np.array([r["compiled_acc"] for r in fold_results])
    majority_accs = np.array([r["majority_acc"] for r in fold_results])

    comp_mean = float(compiled_accs.mean())
    comp_std  = float(compiled_accs.std())
    maj_mean  = float(majority_accs.mean())
    maj_std   = float(majority_accs.std())
    total_mismatches = sum(r["mismatches"] for r in fold_results)

    summary = {
        "dataset":          "Zenodo 7348493 — DNP3 Intrusion Detection Dataset (CC-BY 4.0)",
        "cv_method":        "StratifiedKFold(n_splits=5, shuffle=True, random_state=42)",
        "pipeline":         f"IntForest(n_trees={N_TREES}, max_depth={MAX_DEPTH}, seed={SEED}) + CompiledKernel",
        "n_total":          int(X.shape[0]),
        "n_features":       int(X.shape[1]),
        "compiled_mean":    round(comp_mean, 4),
        "compiled_std":     round(comp_std, 4),
        "majority_mean":    round(maj_mean, 4),
        "majority_std":     round(maj_std, 4),
        "delta_mean":       round(comp_mean - maj_mean, 4),
        "total_mismatches_across_folds": total_mismatches,
        "folds":            fold_results,
    }

    RESULTS_PATH.write_text(json.dumps(summary, indent=2))
    print(f"\nResults saved to {RESULTS_PATH}")

    print(
        f"\n5-FOLD CV: compiled {comp_mean:.4f} ± {comp_std:.4f} "
        f"vs majority {maj_mean:.4f} ± {maj_std:.4f}"
    )
    return summary


if __name__ == "__main__":
    run()
