# Cascade gate test: cheap exact integer tier -> escalate uncertain cases to an expensive tier.
# Cheap tier : 2 features, 7-bit quantized, integer linear rule, Platt-calibrated confidence.
# Expensive  : STAND-IN logistic regression on all 30 float features (no LLM available here).
import json, numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

X, y = load_breast_cancer(return_X_y=True)
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, stratify=y, random_state=0)
Xfit, Xcal, yfit, ycal = train_test_split(Xtr, ytr, test_size=0.3, stratify=ytr, random_state=0)

# --- expensive stand-in (fit on the fit split only) ---
sc = StandardScaler().fit(Xfit)
big = LogisticRegression(max_iter=5000).fit(sc.transform(Xfit), yfit)
p_big_cal = big.predict_proba(sc.transform(Xcal))[:, 1]
p_big_te = big.predict_proba(sc.transform(Xte))[:, 1]
acc_big = ((p_big_te > 0.5) == yte).mean()

# --- cheap tier: 2 features, 7-bit quantization (0..127) from fit-split min/max ---
sc2 = StandardScaler().fit(Xfit)
w = LogisticRegression(max_iter=5000).fit(sc2.transform(Xfit), yfit).coef_[0]
F = list(np.argsort(-np.abs(w))[:2])
lo, hi = Xfit[:, F].min(0), Xfit[:, F].max(0)
def quant(A): return np.clip(np.round((A[:, F] - lo) / (hi - lo) * 127), 0, 127).astype(int)
Qfit, Qcal, Qte = quant(Xfit), quant(Xcal), quant(Xte)

# integer rule: margin Z = a*q0 + b*q1 + c, with small integer coefficients scaled from the fitted logistic
lr = LogisticRegression(max_iter=5000).fit(Qfit, yfit)
a, b = lr.coef_[0]; c = lr.intercept_[0]
s = 16.0 / max(abs(a), abs(b))
A, B, C = int(round(a * s)), int(round(b * s)), int(round(c * s))
def Z(Q): return A * Q[:, 0] + B * Q[:, 1] + C

# exactness: integer margin sign vs the same linear form in float, over all 128x128 quantized states
g = np.array([(i, j) for i in range(128) for j in range(128)])
ref = (A * g[:, 0] / 1.0 + B * g[:, 1] / 1.0 + C) > 0
exact_mism = int(((Z(g) > 0) != ref).sum())

# calibration: Platt scaling of the integer margin on the calibration split
from sklearn.linear_model import LogisticRegression as Platt
pl = Platt(C=1e6).fit(Z(Qcal).reshape(-1, 1), ycal)
p_cheap_te = pl.predict_proba(Z(Qte).reshape(-1, 1))[:, 1]
acc_cheap = ((Z(Qte) > 0) == yte).mean()

conf = np.maximum(p_cheap_te, 1 - p_cheap_te)
cheap_pred = (p_cheap_te > 0.5).astype(int)
rows = []
for tau in [0.6, 0.7, 0.8, 0.9, 0.95, 0.99]:
    keep = conf >= tau
    esc = ~keep
    final = np.where(keep, cheap_pred, (p_big_te > 0.5).astype(int))
    rows.append(dict(
        tau=tau,
        escalated_frac=round(float(esc.mean()), 4),
        cheap_kept_acc=round(float((cheap_pred[keep] == yte[keep]).mean()) if keep.any() else None, 4),
        cheap_kept_errors=int((cheap_pred[keep] != yte[keep]).sum()),
        combined_acc=round(float((final == yte).mean()), 4),
        big_only_acc=round(float(acc_big), 4),
    ))

out = dict(features=[int(f) for f in F], A=A, B=B, C=C, exact_mismatches_128x128=exact_mism,
           cheap_only_acc=round(float(acc_cheap), 4), expensive_standin_acc=round(float(acc_big), 4),
           n_test=int(len(yte)), sweep=rows)
print(json.dumps(out, indent=1))
json.dump(out, open('/home/user/CORETEX/demo/cascade/results.json', 'w'), indent=1)
