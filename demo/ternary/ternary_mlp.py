# Copyright (c) 2026 Jonathan Cook. H3: ternary-quantized MLP weights vs float MLP and compiled LUT, digits, 5 seeds.
import sys, json, numpy as np
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
X, y = load_digits(return_X_y=True); Xb = (X >= 8).astype(np.float32)
res = []
for seed in range(5):
    Xtr, Xte, ytr, yte = train_test_split(Xb, y, test_size=0.3, stratify=y, random_state=seed)
    mlp = MLPClassifier(hidden_layer_sizes=(64,), max_iter=300, random_state=seed).fit(Xtr, ytr)
    float_acc = mlp.score(Xte, yte)
    # ternary: per-layer scale s = mean|w|, weights = sign(w) where |w| > 0.5 s, else 0
    tern = []
    for W, b in zip(mlp.coefs_, mlp.intercepts_):
        s = np.mean(np.abs(W)); T = np.where(np.abs(W) > 0.5 * s, np.sign(W), 0.0)
        alpha = np.sum(np.abs(W) * np.abs(T)) / max(np.sum(T * T), 1e-9)
        tern.append((T * alpha, b))
    def fwd(x):
        h = x
        for i, (W, b) in enumerate(tern):
            h = h @ W + b
            if i < len(tern) - 1: h = np.maximum(h, 0)
        return h.argmax(1)
    tern_acc = float((fwd(Xte) == yte).mean())
    nz = sum(int(np.count_nonzero(t[0])) for t in tern); tot = sum(t[0].size for t in tern)
    res.append(dict(seed=seed, float_mlp=round(float(float_acc), 4), ternary_mlp=round(tern_acc, 4),
                    nonzero_fraction=round(nz / tot, 4), bits_per_weight=1.6))
    print(res[-1], flush=True)
worst = min(r["ternary_mlp"] - r["float_mlp"] for r in res)
print(json.dumps(dict(mean_drop=round(float(np.mean([r["float_mlp"] - r["ternary_mlp"] for r in res])), 4),
                      worst_drop=round(-worst, 4), seeds=res)))
