#!/usr/bin/env python3
"""sklearn MLPClassifier(64,32).predict throughput on the breast-cancer fold 0 (seed 0) test set.

Same model and split as accuracy.py (StratifiedKFold(5, shuffle=True, random_state=0), fold 0).
Correctness check: predictions on the tiled batch must equal the per-row predictions cycled
(a mismatch exits 1). Timing: best-of-5 batch predict over a 1e6-row tile, and best-of-5 for
2000 single-row predict calls. Reports spread (best / median / worst).
"""
import time
import warnings

import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import StratifiedKFold
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.exceptions import ConvergenceWarning

warnings.filterwarnings("ignore", category=ConvergenceWarning)

d = load_breast_cancer()
X, y = d.data.astype(float), d.target.astype(int)
tr, te = next(iter(StratifiedKFold(n_splits=5, shuffle=True, random_state=0).split(X, y)))
model = make_pipeline(StandardScaler(),
                      MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=2000, random_state=0))
model.fit(X[tr], y[tr])
Xte = X[te]
acc_test = float(np.mean(model.predict(Xte) == y[te]))
print(f"MLP fold0 test accuracy {acc_test*100:.2f}% on {len(te)} rows")

N_TILE = 1_000_000
reps = -(-N_TILE // len(Xte))
big = np.tile(Xte, (reps, 1))[:N_TILE]
per_row = model.predict(Xte)
big_pred = model.predict(big)
expect = np.tile(per_row, reps)[:N_TILE]
if not np.array_equal(big_pred, expect):
    raise SystemExit("FAIL: batch predictions differ from per-row predictions")
print(f"correctness: batch predictions on {N_TILE} tiled rows == per-row predictions: OK")


def spread(fn, reps_t, inner):
    ts = []
    for _ in range(reps_t):
        t0 = time.perf_counter()
        fn()
        ts.append((time.perf_counter() - t0) / inner)
    ts.sort()
    return ts[0], ts[len(ts) // 2], ts[-1]


b, m, w = spread(lambda: model.predict(big), 5, N_TILE)
print(f"MLP predict batch  : best {1/b:.4g} rows/s  median {1/m:.4g}  worst {1/w:.4g}  "
      f"({b*1e6:.3f} us/row best)")
single = Xte[:1]
INNER = 2000
b1, m1, w1 = spread(lambda: [model.predict(single) for _ in range(INNER)], 5, INNER)
print(f"MLP predict 1 row  : best {1/b1:.4g} calls/s  median {1/m1:.4g}  worst {1/w1:.4g}  "
      f"({b1*1e6:.1f} us/call best)")
