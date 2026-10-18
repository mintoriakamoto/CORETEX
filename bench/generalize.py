#!/usr/bin/env python3
"""Prequential generalization test for the CORETEX decision layer.

Replays a decision log in time order. Repeat states are served by an exact-match
table; first sightings are where a fitted formula must stand in for the LLM.
Reports how many first sightings a formula can answer, and at what agreement with
the LLM's own label.

Real log:   python3 generalize.py --log decisions.jsonl [--trust trust --risk risk --nu nu --un un --label verdict]
Synthetic:  python3 generalize.py --synthetic        (shape-matched demo; not evidence)
"""
import argparse, csv, json, sys
from collections import Counter, defaultdict
import numpy as np

LABELS = {"approve": 0, "deny": 1, "escalate": 2, "0": 0, "1": 1, "2": 2}
LLM_MS, TABLE_NS = 259.0, 6.2


def load_log(path, f):
    rows = []
    with open(path) as fh:
        it = (json.loads(l) for l in fh if l.strip()) if path.endswith((".jsonl", ".ndjson")) else csv.DictReader(fh)
        for d in it:
            try:
                lab = LABELS[str(d[f.label]).strip().lower()]
                rows.append((int(float(d[f.trust])), int(float(d[f.risk])), int(float(d[f.nu])), int(float(d[f.un])), lab))
            except (KeyError, ValueError):
                continue
    return rows


def synthetic(n=24477, seed=7):
    rng = np.random.default_rng(seed)
    pool = 60000
    w = 1.0 / np.arange(1, pool + 1) ** 0.975
    keys = rng.permutation(1 << 18)[:pool]
    idx = rng.choice(pool, size=n, p=w / w.sum())
    rows = []
    for k in keys[idx]:
        t, r, nu, un = (k >> 10) & 255, (k >> 2) & 255, (k >> 1) & 1, k & 1
        z = -1143 + 40 * t - 32 * r + 900 * nu - 700 * un
        lab = 0 if z >= 2000 else (1 if z <= -2000 else 2)
        if 60 < t < 110 and 150 < r < 200:
            lab = 1
        if rng.random() < 0.03:
            lab = int(rng.integers(3))
        rows.append((int(t), int(r), int(nu), int(un), lab))
    return rows


def feats(X):
    t, r, nu, un = X[:, 0] / 255.0, X[:, 1] / 255.0, X[:, 2], X[:, 3]
    return np.stack([np.ones_like(t), t, r, nu, un, t * r, t * t, r * r, nu * un, t * nu, r * un], 1)


def fit_softmax(F, y, k=3, ridge=1e-3, iters=25):
    n, d = F.shape
    W = np.zeros((d, k))
    Y = np.eye(k)[y]
    for _ in range(iters):
        P = np.exp(F @ W - (F @ W).max(1, keepdims=True)); P /= P.sum(1, keepdims=True)
        g = (F.T @ (P - Y)).ravel(order="F") + ridge * W.ravel(order="F")
        H = np.zeros((d * k, d * k))
        for a in range(k):
            for b in range(k):
                wab = P[:, a] * ((a == b) - P[:, b])
                H[a * d:(a + 1) * d, b * d:(b + 1) * d] = F.T @ (F * wab[:, None])
        H += ridge * np.eye(d * k)
        step = np.linalg.lstsq(H, g, rcond=None)[0]
        W -= step.reshape((d, k), order="F")
        if np.abs(step).max() < 1e-6:
            break
    return W


def predict(W, F):
    Z = F @ W; P = np.exp(Z - Z.max(1, keepdims=True)); return P / P.sum(1, keepdims=True)


def run(rows, refit_every=500, warmup=500):
    memo = defaultdict(Counter)
    seen_X, seen_y = [], []
    W = None
    hits = hit_agree = 0
    first = []  # (model_label, model_conf, nn_label, true)
    by_nunu = defaultdict(list)
    for i, (t, r, nu, un, lab) in enumerate(rows):
        key = (t, r, nu, un)
        if key in memo:
            hits += 1
            hit_agree += memo[key].most_common(1)[0][0] == lab
        elif i >= warmup:
            if W is None:
                W = fit_softmax(feats(np.array(seen_X, float)), np.array(seen_y))
            p = predict(W, feats(np.array([[t, r, nu, un]], float)))[0]
            pts = by_nunu[(nu, un)]
            if pts:
                a = np.array(pts)
                j = int(np.argmin(np.abs(a[:, 0] - t) + np.abs(a[:, 1] - r)))
                nn = int(a[j, 2])
            else:
                nn = int(np.argmax(p))
            first.append((int(np.argmax(p)), float(p.max()), nn, lab))
        if i >= warmup and i % refit_every == 0 and seen_X:
            W = fit_softmax(feats(np.array(seen_X, float)), np.array(seen_y))
        memo[key][lab] += 1
        seen_X.append([t, r, nu, un]); seen_y.append(lab)
        if len(memo[key]) == 1 and memo[key][lab] == 1:
            by_nunu[(nu, un)].append((t, r, lab))
    return hits, hit_agree, first, len(memo)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--log"); ap.add_argument("--synthetic", action="store_true")
    for k, v in [("trust", "trust"), ("risk", "risk"), ("nu", "nu"), ("un", "un"), ("label", "verdict")]:
        ap.add_argument("--" + k, default=v)
    f = ap.parse_args()
    if not f.log and not f.synthetic:
        ap.error("pass --log PATH or --synthetic")
    rows = synthetic() if f.synthetic else load_log(f.log, f)
    n = len(rows)
    hits, hit_agree, first, distinct = run(rows)
    print(f"source: {'SYNTHETIC (method demo, not evidence)' if f.synthetic else f.log}")
    print(f"rows={n} distinct_states={distinct} exact-match ceiling={1 - distinct / n:.2%}")
    print(f"table hits={hits / n:.2%}  agreement on hits={hit_agree / max(hits, 1):.2%}  (label consistency of repeats)")
    if not first:
        print("no scored first sightings"); return
    F = np.array(first)
    m_agree, nn_agree = (F[:, 0] == F[:, 3]).mean(), (F[:, 2] == F[:, 3]).mean()
    print(f"first sightings scored={len(F)} ({len(F) / n:.1%} of rows)")
    print(f"  fitted formula agreement={m_agree:.2%}   nearest-seen-state agreement={nn_agree:.2%}")
    print("  confidence-gated formula (answer if p>=tau, else escalate to LLM):")
    print(f"  {'tau':>6} {'coverage':>9} {'agreement':>10} {'LLM calls/row':>14} {'mean ms/decision':>17}")
    for tau in (0.5, 0.7, 0.8, 0.9, 0.95, 0.99):
        take = F[:, 1] >= tau
        cov = take.mean()
        agr = (F[take, 0] == F[take, 3]).mean() if take.any() else float("nan")
        llm_rows = (len(F) * (1 - cov) + (n - hits - len(F))) / n
        print(f"  {tau:>6.2f} {cov:>9.1%} {agr:>10.2%} {llm_rows:>14.1%} {llm_rows * LLM_MS:>17.2f}")
    base = (n - hits) / n
    print(f"  baseline (table + LLM for every miss): LLM calls/row={base:.1%}  mean ms/decision={base * LLM_MS:.2f}")


if __name__ == "__main__":
    main()
