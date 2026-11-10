"""Runs the pre-registered grid interlock experiments (grid/PREREG.md).

Usage: python -m grid.run_experiments [data_dir]   (default grid/data)
Writes grid/results.json and the generated kernel to grid/build/.
"""
from __future__ import annotations

import json
import platform
import sys
import time
from pathlib import Path

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from grid import interlock as il

SEED = 0
N_TREES, MAX_DEPTH = 64, 14
TRAIN_FILES, TEST_FILES = range(1, 11), range(11, 16)
CALIB_FIT_FILES, CALIB_FILES = range(1, 9), range(9, 11)
TARGET_SERVED_ACCURACY = 0.99
FUZZ_ROWS, FUZZ_CHUNK = 1_000_000, 100_000
LATENCY_ROWS = 20_000
OUT_DIR = Path(__file__).resolve().parent


def split(data, files):
    return data[data["file"].isin(list(files))]


def float_baselines(x_train, y_train, x_test, y_test) -> dict:
    fill = np.nanmedian(x_train, axis=0)
    def clean(x):
        return np.where(np.isfinite(x), x, fill)
    rf = RandomForestClassifier(n_estimators=200, n_jobs=-1, random_state=SEED)
    lr = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000))
    out = {}
    for name, model in (("float_random_forest", rf), ("logistic_regression", lr)):
        model.fit(clean(x_train), y_train)
        out[name] = float((model.predict(clean(x_test)) == y_test).mean())
    return out


def choose_min_margin(data, cols, scheme, n_classes) -> int:
    """Smallest margin whose served rows reach the target accuracy on calibration files."""
    fit, cal = split(data, CALIB_FIT_FILES), split(data, CALIB_FILES)
    quant = il.Quantizer.fit(fit[cols].to_numpy())
    forest = il.train_int_forest(quant.transform(fit[cols].to_numpy()),
                                 il.labels_for(fit["scenario"].to_numpy(), scheme),
                                 n_classes, n_trees=N_TREES, max_depth=MAX_DEPTH, seed=SEED)
    x_cal = cal[cols].to_numpy()
    verdict, margin = il.decide_from_votes(spec_votes_chunked(forest, quant.transform(x_cal)))
    correct = verdict == il.labels_for(cal["scenario"].to_numpy(), scheme)
    in_range = quant.in_range(x_cal)
    for m in range(0, N_TREES + 1, 2):
        served = in_range & (margin >= m)
        if served.sum() and correct[served].mean() >= TARGET_SERVED_ACCURACY:
            return m
    return N_TREES


def spec_votes_chunked(forest, x_int, chunk=FUZZ_CHUNK):
    return np.concatenate([il.spec_votes(forest, x_int[i:i + chunk])
                           for i in range(0, len(x_int), chunk)])


def exactness(kernel, forest, x_test_int, n_features) -> dict:
    rng = np.random.default_rng(SEED)
    fuzz_mismatch = 0
    for _ in range(FUZZ_ROWS // FUZZ_CHUNK):
        fuzz = rng.integers(0, il.QUANT_MAX + 1, (FUZZ_CHUNK, n_features), dtype=np.int16)
        fuzz_mismatch += il.count_mismatches(kernel, forest, fuzz)
    return {"test_rows": len(x_test_int),
            "test_mismatches": il.count_mismatches(kernel, forest, x_test_int),
            "fuzz_rows": FUZZ_ROWS, "fuzz_mismatches": fuzz_mismatch}


def must_fail(forest, quant, n_features, x_test_int, x_test_float) -> dict:
    """Corrupt one threshold in the kernel only (send every row one way at tree 0's
    root); verification against the untouched spec must catch it."""
    root = forest.roots[0]
    feat, thr = forest.feature[root], forest.threshold[root]
    broken = forest.threshold.copy()
    broken[root] = il.QUANT_MAX if thr < il.QUANT_MAX // 2 else -1
    corrupt = il.IntForest(forest.feature, broken, forest.left, forest.right,
                           forest.leaf_class, forest.roots, forest.n_classes)
    kernel = il.CompiledKernel(il.render_c(corrupt, n_features), n_features,
                               forest.n_classes, OUT_DIR / "build" / "corrupt")
    gate = il.Gate(kernel, quant, min_margin=0)
    mismatches = gate.verify(forest, x_test_int)
    try:
        gate.serve(x_test_float[:10])
        refused = False
    except il.VerificationError:
        refused = True
    return {"flipped_node": int(root), "feature": int(feat), "original_threshold": int(thr),
            "mismatches_detected": mismatches, "gate_refused": refused}


def latency(kernel, x_test_int) -> dict:
    sample = x_test_int[:LATENCY_ROWS]
    kernel.time_each_ns(sample[:1000])  # warm caches
    ns, overhead = kernel.time_each_ns(sample)
    net = ns - int(np.median(overhead))
    reps = []
    for _ in range(7):
        start = time.perf_counter()
        kernel.decide(x_test_int)
        reps.append(time.perf_counter() - start)
    return {"rows_timed": int(len(sample)),
            "timer_overhead_ns_median": int(np.median(overhead)),
            "net_ns_p50": float(np.percentile(net, 50)),
            "net_ns_p99": float(np.percentile(net, 99)),
            "net_ns_max": float(net.max()),
            "batch_rows": int(len(x_test_int)),
            "batch_decisions_per_s_best_of_7": float(len(x_test_int) / min(reps))}


def run_scheme(data, cols, scheme) -> dict:
    n_classes = len(il.CLASS_NAMES[scheme])
    train, test = split(data, TRAIN_FILES), split(data, TEST_FILES)
    x_train, x_test = train[cols].to_numpy(), test[cols].to_numpy()
    y_train = il.labels_for(train["scenario"].to_numpy(), scheme)
    y_test = il.labels_for(test["scenario"].to_numpy(), scheme)

    quant = il.Quantizer.fit(x_train)
    x_train_int, x_test_int = quant.transform(x_train), quant.transform(x_test)
    forest = il.train_int_forest(x_train_int, y_train, n_classes,
                                 n_trees=N_TREES, max_depth=MAX_DEPTH, seed=SEED)
    kernel = il.CompiledKernel(il.render_c(forest, len(cols)), len(cols), n_classes,
                               OUT_DIR / "build" / scheme)
    min_margin = choose_min_margin(data, cols, scheme, n_classes)
    gate = il.Gate(kernel, quant, min_margin)
    verify_mismatches = gate.verify(forest, x_test_int)
    verdict, served = gate.serve(x_test)
    correct = verdict == y_test

    result = {
        "classes": il.CLASS_NAMES[scheme],
        "train_rows": int(len(y_train)), "test_rows": int(len(y_test)),
        "test_class_counts": np.bincount(y_test, minlength=n_classes).tolist(),
        "forest": {"trees": N_TREES, "max_depth": MAX_DEPTH, "nodes": int(len(forest.feature))},
        "compiled_accuracy": float(correct.mean()),
        "baselines": float_baselines(x_train, y_train, x_test, y_test),
        "confusion_compiled": confusion(y_test, verdict, n_classes),
        "gate": {"min_margin": min_margin, "verify_mismatches": verify_mismatches,
                 "served_fraction": float(served.mean()),
                 "served_accuracy": float(correct[served].mean()) if served.any() else None,
                 "escalated_fraction": float(1 - served.mean()),
                 "escalated_out_of_range": float((~quant.in_range(x_test)).mean())},
        "exactness": exactness(kernel, forest, x_test_int, len(cols)),
        "must_fail": must_fail(forest, quant, len(cols), x_test_int, x_test),
        "latency": latency(kernel, x_test_int),
    }
    if scheme == "binary":
        result["detection"] = detection_rates(y_test, verdict, served)
    return result


def confusion(y_true, y_pred, n_classes) -> list[list[int]]:
    matrix = np.zeros((n_classes, n_classes), dtype=int)
    np.add.at(matrix, (y_true, y_pred), 1)
    return matrix.tolist()


def detection_rates(y_test, verdict, served) -> dict:
    attack, benign = y_test == 1, y_test == 0
    return {"attack_detection_rate": float(verdict[attack].mean()),
            "false_alarm_rate": float(verdict[benign].mean()),
            "served_attack_detection_rate": float(verdict[attack & served].mean()),
            "served_false_alarm_rate": float(verdict[benign & served].mean())}


def unseen_families(data, cols) -> dict:
    """Train without one attack family; measure how much of it is flagged in test files."""
    out = {}
    for name, scenarios in il.ATTACK_FAMILIES.items():
        held = data["scenario"].isin(list(scenarios))
        train = split(data[~held], TRAIN_FILES)
        test = split(data, TEST_FILES)
        quant = il.Quantizer.fit(train[cols].to_numpy())
        forest = il.train_int_forest(quant.transform(train[cols].to_numpy()),
                                     il.labels_for(train["scenario"].to_numpy(), "binary"),
                                     2, n_trees=N_TREES, max_depth=MAX_DEPTH, seed=SEED)
        verdict, _ = il.decide_from_votes(
            spec_votes_chunked(forest, quant.transform(test[cols].to_numpy())))
        y = il.labels_for(test["scenario"].to_numpy(), "binary")
        family = test["scenario"].isin(list(scenarios)).to_numpy()
        out[name] = {"held_out_rows": int(family.sum()),
                     "flagged_as_attack": float(verdict[family].mean()),
                     "false_alarm_rate_on_benign": float(verdict[y == 0].mean())}
    return out


def main() -> None:
    data_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT_DIR / "data"
    data = il.load_dataset(data_dir)
    cols = il.feature_columns(data)
    results = {
        "conditions": {"date": time.strftime("%Y-%m-%d"), "cpu": platform.processor() or
                       platform.machine(), "python": platform.python_version(),
                       "seed": SEED, "rows": int(len(data)), "features": len(cols),
                       "train_files": list(TRAIN_FILES), "test_files": list(TEST_FILES)},
        "binary": run_scheme(data, cols, "binary"),
        "triple": run_scheme(data, cols, "triple"),
        "unseen_attack_family": unseen_families(data, cols),
    }
    (OUT_DIR / "results.json").write_text(json.dumps(results, indent=1))
    print(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
