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
        self.h = FanIn(sparse_mask(128, 64, rng), 128)
        self.o = FanIn(sparse_mask(10, 128, rng), 10)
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
        for i in range(0, len(Xt), 128):
            idx = perm[i:i+128]; loss = nn.functional.cross_entropy(net(Xt[idx]), yt[idx])
            opt.zero_grad(); loss.backward(); opt.step()
    Wh, bh = quantize(net.h); Wo, bo = quantize(net.o)
    ht = neuron_tables(Wh, bh, net.h.mask.numpy())
    hid_int = eval_tables(ht, Xte.astype(np.int64), 128)
    Wf = (net.h.W * net.h.mask).detach().numpy().astype(np.float64); bf = net.h.b.detach().numpy().astype(np.float64)
    hid_float = ((Xte.astype(np.float64) @ Wf.T + bf) >= 0).astype(np.uint8)
    scores = hid_int.astype(np.int64) @ Wo.T + bo
    pred_int = scores.argmax(1)
    pred_float = (hid_float.astype(np.float64) @ (Wo / 64.0).T + bo / 64.0).argmax(1)
    rows.append(dict(seed=seed, hidden_bit_disagreement=round(float((hid_int != hid_float).mean()), 5),
                     prediction_disagreement=round(float((pred_int != pred_float).mean()), 5),
                     fanin_int_acc=round(float((pred_int == yte).mean()), 4)))
    print(rows[-1], flush=True)
json.dump(rows, open("check2_corrected.json", "w"), indent=1)
