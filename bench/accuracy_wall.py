"""The accuracy wall: what does a 2^18-cell LUT cost you in correctness?
Logistic regression on a NONLINEAR boundary, then quantize the input space into a LUT
and measure how much accuracy the table loses as a function of bits per feature.
"""
import numpy as np
rng = np.random.default_rng(7)

def make_data(d, n=200000):
    X = rng.normal(0, 1, (n, d))
    # nonlinear true boundary: sign of a quadratic form + interaction
    w = rng.normal(0, 1, d)
    q = (X**2).sum(1) - d*0.9            # radial term
    inter = (X[:, 0] * X[:, 1]) if d > 1 else 0
    logit = 1.6*(X @ w)/np.sqrt(d) + 1.1*q + 0.8*inter
    p = 1/(1+np.exp(-logit))
    y = (rng.random(n) < p).astype(np.int8)
    return X, y

def fit_lr(X, y, iters=400, lr=0.5):
    n, d = X.shape
    W = np.zeros(d); b = 0.0
    for _ in range(iters):
        z = X @ W + b
        p = 1/(1+np.exp(-z))
        g = p - y
        W -= lr * (X.T @ g)/n
        b -= lr * g.mean()
    return W, b

def acc(W, b, X, y):
    return ((X @ W + b > 0).astype(np.int8) == y).mean()

print(f"{'d':>3} {'bits/feat':>10} {'cells':>10} {'table':>10} {'LR acc':>8} {'LUT acc':>8} {'lost':>7}")
print("-"*70)
for d in [2, 3, 5, 8]:
    X, y = make_data(d)
    ntr = 120000
    Xtr, ytr, Xte, yte = X[:ntr], y[:ntr], X[ntr:], y[ntr:]
    W, b = fit_lr(Xtr, ytr)
    base = acc(W, b, Xte, yte)
    # LUT: quantize each feature to `bits`, build table from training data
    for bits in [2, 3, 4, 5, 6, 7, 8]:
        cells = 1 << (bits*d)
        if cells > (1<<24): continue
        levels = 1 << bits
        # bin edges from training quantiles (equal-frequency quantization)
        edges = [np.quantile(Xtr[:, j], np.linspace(0,1,levels+1)[1:-1]) for j in range(d)]
        def idx(A):
            I = np.zeros(len(A), dtype=np.int64)
            for j in range(d):
                q = np.searchsorted(edges[j], A[:, j])
                I = (I << bits) | q
            return I
        Itr = idx(Xtr)
        # table: majority label per cell, Laplace-smoothed toward the LR decision
        lut = np.zeros(cells, dtype=np.int8)
        cnt = np.bincount(Itr, minlength=cells)
        pos = np.bincount(Itr, weights=ytr, minlength=cells)
        prior = ytr.mean()
        lut = ((pos + 1.0*prior) / (cnt + 1.0) > 0.5).astype(np.int8)
        # 2-bit packed size
        tbl_bytes = cells*2/8
        lut_acc = (lut[idx(Xte)] == yte).mean()
        if bits*d in (12,15,18,20,24) or bits==8:
            print(f"{d:>3} {bits:>10} {cells:>10} {tbl_bytes:>9.0f}B {base:>8.3f} {lut_acc:>8.3f} {base-lut_acc:>7.3f}")
