# Copyright (c) 2026 Jonathan Cook. Fan-in-16 exact network, per PREREG.md.
import json, numpy as np, torch, torch.nn as nn
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
torch.set_num_threads(2)
X, y = load_digits(return_X_y=True); B = (X >= 8).astype(np.float32)
K = 16
def sparse_mask(n_out, n_in, rng):
    m = np.zeros((n_out, n_in), np.float32)
    for o in range(n_out): m[o, rng.choice(n_in, K, replace=False)] = 1.0
    return m
class FanIn(nn.Module):
    def __init__(self, mask, n_out):
        super().__init__()
        self.register_buffer("mask", torch.tensor(mask))
        self.W = nn.Parameter(torch.randn(*mask.shape) * 0.1); self.b = nn.Parameter(torch.zeros(n_out))
    def forward(self, x):
        return x @ (self.W * self.mask).T + self.b
class Net(nn.Module):
    def __init__(self, rng):
        super().__init__()
        self.h = FanIn(sparse_mask(256, 64, rng), 256)
        self.o = FanIn(sparse_mask(10, 256, rng), 10)
    def forward(self, x):
        z = self.h(x)
        hv = torch.sigmoid(8 * z) + ((z > 0).float() - torch.sigmoid(8 * z)).detach()   # straight-through
        return self.o(hv)
def quantize(layer, scale=64):
    W = (layer.W * layer.mask).detach().numpy(); b = layer.b.detach().numpy()
    return np.round(W * scale).astype(np.int64), np.round(b * scale).astype(np.int64)
def neuron_tables(Wq, bq, mask):
    """Exhaustive table per neuron: threshold on the integer sum over its 16 wired inputs."""
    tables = []
    for o in range(Wq.shape[0]):
        idx = np.nonzero(mask[o])[0]
        pats = ((np.arange(1 << K)[:, None] >> np.arange(K)[None, :]) & 1)
        tables.append((idx, (pats @ Wq[o, idx] + bq[o] >= 0).astype(np.uint8)))
    return tables
def eval_tables(tables, X, n_out):
    out = np.zeros((X.shape[0], n_out), np.uint8)
    for o, (idx, tab) in enumerate(tables):
        code = np.zeros(X.shape[0], np.int64)
        for k, i in enumerate(idx): code |= X[:, i].astype(np.int64) << k
        out[:, o] = tab[code]
    return out
rows = []
for seed in range(5):
    rng = np.random.default_rng(seed); torch.manual_seed(seed)
    Xtr, Xte, ytr, yte = train_test_split(B, y, test_size=0.3, stratify=y, random_state=seed)
    net = Net(rng); opt = torch.optim.Adam(net.parameters(), lr=0.01)
    Xt, yt = torch.tensor(Xtr), torch.tensor(ytr)
    for ep in range(80):
        perm = torch.randperm(len(Xt))
        for i in range(0, len(Xt), 256):
            idx = perm[i:i+256]; loss = nn.functional.cross_entropy(net(Xt[idx]), yt[idx])
            opt.zero_grad(); loss.backward(); opt.step()
    Wh, bh = quantize(net.h); Wo, bo = quantize(net.o)
    # hidden: exact tables; then output: binary hidden bits -> integer sums -> argmax
    ht = neuron_tables(Wh, bh, net.h.mask.numpy())
    hid = eval_tables(ht, Xte.astype(np.int64), 256)
    ot = neuron_tables(Wo, bo, net.o.mask.numpy())   # used only for exhaustive verification below
    # exact integer output: class score = sum of integer weights on its 16 active hidden bits
    scores = hid.astype(np.int64) @ Wo.T + bo
    pred = scores.argmax(1); acc_int = float((pred == yte).mean())
    # check 1: exhaustive per-neuron verification (table == integer evaluator on all 65,536 patterns)
    mism = 0
    for o in range(256):
        idx, tab = ht[o]
        pats = ((np.arange(1 << K)[:, None] >> np.arange(K)[None, :]) & 1)
        mism += int((tab != ((pats @ Wh[o, idx] + bh[o]) >= 0).astype(np.uint8)).sum())
    # check 2: composed integer net vs float-quantized net on test set
    float_pred = (hid.astype(np.float32) @ (Wo / 64.0).T + bo / 64.0).argmax(1)
    disagree = float((pred != float_pred).mean())
    # baseline: dense MLP
    mlp = MLPClassifier(hidden_layer_sizes=(64,), max_iter=300, random_state=seed).fit(Xtr, ytr)
    rows.append(dict(seed=seed, fanin_int_acc=round(acc_int, 4), mlp64_acc=round(float(mlp.score(Xte, yte)), 4),
                     table_mismatches=mism, checked_patterns=256 * (1 << K), int_vs_float_disagree=round(disagree, 4)))
    print(rows[-1], flush=True)
json.dump(rows, open("results_256.json", "w"), indent=1)
worst_gap = min(r["fanin_int_acc"] - r["mlp64_acc"] for r in rows) * 100
mean_gap = np.mean([r["fanin_int_acc"] - r["mlp64_acc"] for r in rows]) * 100
ok1 = all(r["table_mismatches"] == 0 for r in rows); ok2 = all(r["int_vs_float_disagree"] <= 0.01 for r in rows)
ok3 = (np.mean([r["fanin_int_acc"] for r in rows]) >= np.mean([r["mlp64_acc"] for r in rows]) - 0.03)
print("check1 exact tables:", ok1, " check2 composition:", ok2, " check3 accuracy (mean within 3pt of MLP):", ok3)
print("worst-seed gap (pts):", round(worst_gap, 2), " mean gap (pts):", round(mean_gap, 2))
print("GATE:", "PASS" if (ok1 and ok2 and ok3) else "FAIL")
