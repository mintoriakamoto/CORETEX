"""Exploratory checks after the pre-registered run (not pre-registered; tier R at most).

1. Random row split vs held-out files: does a random split inflate accuracy?
2. Smaller forests: latency vs accuracy on held-out files.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split

from grid import interlock as il
from grid.run_experiments import OUT_DIR, SEED, TEST_FILES, TRAIN_FILES, split


def random_split_vs_files(data, cols) -> dict:
    x = data[cols].to_numpy()
    x = np.where(np.isfinite(x), x, 0.0)
    y = il.labels_for(data["scenario"].to_numpy(), "binary")
    x_tr, x_te, y_tr, y_te = train_test_split(x, y, test_size=0.3, random_state=SEED, stratify=y)
    rf = RandomForestClassifier(n_estimators=200, n_jobs=-1, random_state=SEED).fit(x_tr, y_tr)
    by_file = split(data, TEST_FILES)
    return {"random_70_30_accuracy": float((rf.predict(x_te) == y_te).mean()),
            "random_split_majority_baseline": float(max(y_te.mean(), 1 - y_te.mean())),
            "heldout_files_majority_baseline": float(
                il.labels_for(by_file["scenario"].to_numpy(), "binary").mean())}


def small_forests(data, cols) -> list[dict]:
    train, test = split(data, TRAIN_FILES), split(data, TEST_FILES)
    quant = il.Quantizer.fit(train[cols].to_numpy())
    x_tr, x_te = quant.transform(train[cols].to_numpy()), quant.transform(test[cols].to_numpy())
    y_tr = il.labels_for(train["scenario"].to_numpy(), "binary")
    y_te = il.labels_for(test["scenario"].to_numpy(), "binary")
    rows = []
    for trees, depth in ((1, 6), (4, 8), (16, 8), (16, 12)):
        forest = il.train_int_forest(x_tr, y_tr, 2, n_trees=trees, max_depth=depth, seed=SEED)
        kernel = il.CompiledKernel(il.render_c(forest, len(cols)), len(cols), 2,
                                   OUT_DIR / "build" / f"small_{trees}_{depth}")
        verdict, _ = kernel.decide(x_te)
        kernel.time_each_ns(x_te[:1000])
        ns, overhead = kernel.time_each_ns(x_te[:20000])
        net = ns - int(np.median(overhead))
        rows.append({"trees": trees, "max_depth": depth,
                     "mismatches_vs_spec": il.count_mismatches(kernel, forest, x_te),
                     "accuracy": float((verdict == y_te).mean()),
                     "false_alarm_rate": float(verdict[y_te == 0].mean()),
                     "net_ns_p50": float(np.percentile(net, 50)),
                     "net_ns_p99": float(np.percentile(net, 99))})
    return rows


if __name__ == "__main__":
    data = il.load_dataset(OUT_DIR / "data")
    cols = il.feature_columns(data)
    out = {"random_vs_files": random_split_vs_files(data, cols),
           "small_forests": small_forests(data, cols)}
    (OUT_DIR / "results_exploratory.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
