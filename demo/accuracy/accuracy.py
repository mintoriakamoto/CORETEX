#!/usr/bin/env python3
"""
CORETEX-style integer rule vs float baselines on real scikit-learn datasets.

Pipeline per dataset (repeated stratified 5-fold CV, seeds 0..4 -> 25 folds):
  1. Float baselines on all features: logistic regression, Fisher LDA,
     MLPClassifier(64,32), GradientBoostingClassifier.
  2. CORETEX-style rule: choose k features (k=2 and k=3) by |standardized LR
     coefficient| on the TRAIN fold, quantize each to 7-bit codes 0..127 with
     TRAIN-fold min/max (test values clipped), fit a linear rule on the codes,
     scale the coefficients to integers, decide with an integer threshold
     (approve iff Z > 0).
     Variants: "float" (unrounded weights on quantized inputs, the reference
     for integerization loss) and "int" at three coefficient scales
     (max |coef| = 4, 40, 400; 40 matches the kernel's coefficient grain).
  3. Exactness of each integer rule versus its own float64 spec, by full
     enumeration of the quantized domain (k=2: 128^2 = 16,384 states;
     k=3: 128^3 = 2,097,152 states), plus an interval argument for float64.

Outputs (written next to this file):
  results.json         per-fold accuracies, agreement, exactness, summaries
  rule_k2_bc.txt       integer rule + tested rows for kernel_int.c (breast cancer, seed 0, fold 0)
"""
import json
import os
import time
import warnings

import numpy as np
from sklearn.datasets import load_breast_cancer, load_digits
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore", category=ConvergenceWarning)
HERE = os.path.dirname(os.path.abspath(__file__))
QMAX = 127
SEEDS = (0, 1, 2, 3, 4)
KS = (2, 3)
MX_LIST = (4, 40, 400)


def load(name):
    if name == "breast_cancer":  # 569 samples, 30 features, y=1 benign
        d = load_breast_cancer()
        return d.data.astype(float), d.target.astype(int)
    if name == "digits_ge5":  # 1797 samples, 64 features, y=1 digit>=5
        d = load_digits()
        return d.data.astype(float), (d.target >= 5).astype(int)
    raise ValueError(name)


def quantize(x, lo, hi):
    span = np.where(hi > lo, hi - lo, 1.0)
    q = np.rint((x - lo) / span * QMAX)  # round half to even
    return np.clip(q, 0, QMAX).astype(np.int64)


def fit_quant_rule(Xtr, ytr, k):
    """Select k features on the train fold, quantize, fit linear rule on codes."""
    sc = StandardScaler().fit(Xtr)
    lr_all = LogisticRegression(max_iter=10000).fit(sc.transform(Xtr), ytr)
    idx = np.argsort(-np.abs(lr_all.coef_[0]))[:k]
    lo = Xtr[:, idx].min(0)
    hi = Xtr[:, idx].max(0)
    Q = quantize(Xtr[:, idx], lo, hi).astype(float)
    mu, sd = Q.mean(0), Q.std(0)
    sd = np.where(sd > 0, sd, 1.0)
    lq = LogisticRegression(max_iter=10000).fit((Q - mu) / sd, ytr)
    w = lq.coef_[0] / sd                              # weights on raw codes
    w0 = lq.intercept_[0] - np.sum(lq.coef_[0] * mu / sd)
    return dict(k=k, idx=idx, lo=lo, hi=hi, w=w, w0=float(w0))


def integerize(rule, mx):
    s = mx / np.max(np.abs(rule["w"]))
    A = np.rint(s * rule["w"]).astype(np.int64)
    B = int(np.rint(s * rule["w0"]))
    return dict(A=A, B=B, scale=float(s), mx=mx)


def exactness(ir, rule):
    """Enumerate the full quantized domain and compare integer kernel with float64 spec."""
    k = len(ir["A"])
    axes = np.indices((QMAX + 1,) * k).reshape(k, -1).T.astype(np.int64)
    Z = ir["B"] + axes @ ir["A"]                                   # exact int64
    Zf = ir["B"] + axes.astype(np.float64) @ ir["A"].astype(np.float64)  # float64 spec
    zf_real = rule["w0"] + axes.astype(np.float64) @ rule["w"]    # unrounded real-valued rule
    bound = abs(ir["B"]) + QMAX * int(np.sum(np.abs(ir["A"])))
    return dict(
        states=int(axes.shape[0]),
        int_vs_float64spec_mismatch=int(np.count_nonzero((Z > 0) != (Zf > 0))),
        zero_states=int(np.count_nonzero(Z == 0)),
        max_abs_Z=int(np.max(np.abs(Z))),
        bound_abs_Z=int(bound),
        float64_exact_bound_ok=bool(bound < 2**53),
        int16_bound_ok=bool(bound < 32767),
        int_vs_unrounded_real_disagree=int(np.count_nonzero((Z > 0) != (zf_real > 0))),
    )


def sk_models():
    return {
        "float_logreg_30f": make_pipeline(StandardScaler(), LogisticRegression(max_iter=10000)),
        "fisher_lda_30f": LinearDiscriminantAnalysis(),
        "mlp_64_32": make_pipeline(
            StandardScaler(),
            MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=2000, random_state=0)),
        "gradient_boosting_100": GradientBoostingClassifier(random_state=0),
    }


def run_dataset(name, export_bc=False):
    X, y = load(name)
    acc = {}          # model -> list of (seed, fold, acc)
    agree = {}        # model -> list of fraction agreeing with its float reference
    exact = {}        # rule label -> list of exactness dicts
    t0 = time.time()
    for seed in SEEDS:
        skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)
        for fold, (tr, te) in enumerate(skf.split(X, y)):
            Xtr, ytr, Xte, yte = X[tr], y[tr], X[te], y[te]
            rec = lambda m, v: acc.setdefault(m, []).append((seed, fold, float(v)))
            # 1. float baselines
            for mname, model in sk_models().items():
                model.fit(Xtr, ytr)
                rec(mname, np.mean(model.predict(Xte) == yte))
            # 2. CORETEX-style rules
            for k in KS:
                rule = fit_quant_rule(Xtr, ytr, k)
                Qte = quantize(Xte[:, rule["idx"]], rule["lo"], rule["hi"])
                zf = rule["w0"] + Qte.astype(float) @ rule["w"]
                dec_float = zf > 0
                rec(f"coretex_float_q_k{k}", np.mean(dec_float == yte))
                for mx in MX_LIST:
                    ir = integerize(rule, mx)
                    Z = ir["B"] + Qte @ ir["A"]
                    dec_int = Z > 0
                    lab = f"coretex_int_k{k}_mx{mx}"
                    rec(lab, np.mean(dec_int == yte))
                    agree.setdefault(lab, []).append(float(np.mean(dec_int == dec_float)))
                    exact.setdefault(lab, []).append(exactness(ir, rule))
                    if export_bc and seed == SEEDS[0] and fold == 0 and k == 2 and mx == 40:
                        write_export(ir, Qte, yte, rule)
    # summaries
    summ = {}
    for m, rows in acc.items():
        a0 = np.array([r[2] for r in rows if r[0] == SEEDS[0]])
        aall = np.array([r[2] for r in rows])
        summ[m] = dict(
            seed0_mean=float(a0.mean()), seed0_std=float(a0.std(ddof=1)),
            all25_mean=float(aall.mean()), all25_std=float(aall.std(ddof=1)),
            n_folds=len(aall),
        )
    ag = {m: dict(mean=float(np.mean(v)), min=float(np.min(v))) for m, v in agree.items()}
    ex = {}
    for lab, lst in exact.items():
        ex[lab] = dict(
            folds=len(lst),
            states_per_fold=lst[0]["states"],
            total_int_vs_float64spec_mismatch=sum(d["int_vs_float64spec_mismatch"] for d in lst),
            total_zero_states=sum(d["zero_states"] for d in lst),
            all_float64_exact=all(d["float64_exact_bound_ok"] for d in lst),
            all_int16_ok=all(d["int16_bound_ok"] for d in lst),
            max_abs_Z=max(d["max_abs_Z"] for d in lst),
            int_vs_unrounded_real_disagree_mean_states=float(
                np.mean([d["int_vs_unrounded_real_disagree"] / d["states"] for d in lst])),
        )
    print(f"[{name}] done in {time.time() - t0:.1f}s", flush=True)
    return dict(n=int(X.shape[0]), d=int(X.shape[1]), summary=summ,
                int_vs_float_test_agreement=ag, exactness=ex,
                raw_folds=acc)


def write_export(ir, Qte, yte, rule):
    """Plain-text rule + test rows for kernel_int.c.

    Line 1: k B A1 .. Ak           (Z = B + sum Ai * code_i, approve iff Z > 0)
    Line 2: N                      (number of test rows exported)
    N lines: code_1 .. code_k decision(0/1, from numpy integer rule)
    Last : expected_positive_over_tile for TOTAL rows (computed by numpy, tile = test rows cycled)
    """
    dec = (ir["B"] + Qte @ ir["A"]) > 0
    N = len(dec)
    total = 100_000_000
    full, rem = divmod(total, N)
    expected_pos = full * int(dec.sum()) + int(dec[:rem].sum())
    with open(os.path.join(HERE, "rule_k2_bc.txt"), "w") as f:
        f.write(" ".join(str(v) for v in [2, ir["B"], *ir["A"].tolist()]) + "\n")
        f.write(f"{N}\n")
        for row, d in zip(Qte, dec):
            f.write(f"{row[0]} {row[1]} {int(d)}\n")
        f.write(f"{total} {expected_pos}\n")
    print("wrote rule_k2_bc.txt: B=%d A=%s N=%d expected_pos(1e8 tile)=%d" %
          (ir["B"], ir["A"].tolist(), N, expected_pos), flush=True)


def main():
    out = {}
    out["breast_cancer"] = run_dataset("breast_cancer", export_bc=True)
    out["digits_ge5"] = run_dataset("digits_ge5")
    out["config"] = dict(seeds=list(SEEDS), ks=list(KS), mx_list=list(MX_LIST), qmax=QMAX,
                         feature_selection="top-k |standardized LR coef| on train fold",
                         quantization="train-fold min/max, round-half-even, clip to 0..127")
    with open(os.path.join(HERE, "results.json"), "w") as f:
        json.dump(out, f, indent=1)
    for ds in ("breast_cancer", "digits_ge5"):
        print(f"\n== {ds} (n={out[ds]['n']}, d={out[ds]['d']}) ==")
        for m, s in out[ds]["summary"].items():
            print(f"{m:28s} seed0 {s['seed0_mean']*100:6.2f} +- {s['seed0_std']*100:5.2f}   "
                  f"all25 {s['all25_mean']*100:6.2f} +- {s['all25_std']*100:5.2f}")
        for lab, e in out[ds]["exactness"].items():
            print(f"exact {lab:26s} states={e['states_per_fold']} folds={e['folds']} "
                  f"mismatch_vs_f64spec={e['total_int_vs_float64spec_mismatch']} "
                  f"zeros={e['total_zero_states']} max|Z|={e['max_abs_Z']} "
                  f"int16_ok={e['all_int16_ok']} f64_ok={e['all_float64_exact']}")


if __name__ == "__main__":
    main()
