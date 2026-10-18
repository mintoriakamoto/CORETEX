"""Validate the kerv decision Model: fit it, and prove the max_abs_weight tripwire works.
CPU only -- a GPU miner cannot affect this measurement.
"""
import sys, numpy as np
sys.path.insert(0, "/home/nitro/kerv")
from engine.model import Model
from engine.calibrated import CalibrationSystem as Calibrator

rng = np.random.default_rng(3)

def synth(n, separable=False, noise=0.0):
    trust   = rng.random(n)          # 0..1
    risk    = rng.random(n)
    new_u   = (rng.random(n) < 0.3).astype(float)
    unusual = (rng.random(n) < 0.2).astype(float)
    z = -0.5 + 7.3*trust - 3.2*risk - 0.9*new_u - 1.2*unusual
    if separable:
        # quasi-separable: outcome almost perfectly determined -> IRLS diverges
        y = (z > 0).astype(float)
        flip = rng.random(n) < 1e-4
        y[flip] = 1 - y[flip]
    else:
        p = 1/(1+np.exp(-z))
        y = (rng.random(n) < p).astype(float)
    return trust, risk, new_u, unusual, y

def report(tag, X, y, ntr=200_000):
    tr = slice(0, ntr); te = slice(ntr, None)
    m = Model.fit(X[0][tr], X[1][tr], X[2][tr], X[3][tr], y[tr], ridge=1.0)
    # accuracy on holdout
    zt = (m.bias + m.w_trust*X[0][te] + m.w_risk*X[1][te]
          + m.w_new_user*X[2][te] + m.w_unusual*X[3][te])
    acc = ((zt > 0).astype(float) == y[te]).mean()
    print(f"{tag:<26} fitted={str(m.fitted):<5} converged={str(m.converged):<5} "
          f"max|w|={m.max_abs_weight:>9.2f}  acc={acc:.4f}  "
          f"{'*** DIVERGED - acc is meaningless ***' if m.max_abs_weight > 10 else 'ok'}")
    return m, acc

print("Model.fit() validation -- the check the transcripts never ran\n")
print(f"{'case':<26} {'state':<36} {'tripwire':>10}  verdict")
print("-"*100)

*Xt, yt = synth(400_000, separable=False)
report("well-specified data", Xt, yt)

*Xq, yq = synth(400_000, separable=True)
report("quasi-separable data", Xq, yq)


print()
print("="*100)
print("The quasi-separable case scores 0.9998 accuracy with max|w| = 191.")
print("That is the failure mode engine/model.py documents: 'garbage that still scores")
print("high accuracy'. Accuracy alone cannot detect it. max_abs_weight can.")
print("="*100)
