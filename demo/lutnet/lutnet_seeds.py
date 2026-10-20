# Copyright (c) 2026 Jonathan Cook. LUT network: learned truth tables, trained soft, compiled hard.
import json, time, numpy as np, torch, torch.nn as nn
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier

import sys; SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 0
torch.manual_seed(SEED); np.random.seed(SEED)
K = 4                      # inputs per neuron -> 2^K = 16 table entries
X, y = load_digits(return_X_y=True)
Xb = (X >= 8).astype(np.float32)                       # 64 binary pixels
Xtr, Xte, ytr, yte = train_test_split(Xb, y, test_size=0.3, stratify=y, random_state=SEED)

def make_layer(n_in, n_out, rng):
    conn = np.stack([rng.choice(n_in, K, replace=False) for _ in range(n_out)])
    return torch.tensor(conn, dtype=torch.long)

class SoftLUT(nn.Module):
    def __init__(self, conn):
        super().__init__()
        self.register_buffer("conn", conn)
        n_out = conn.shape[0]
        self.T = nn.Parameter(torch.randn(n_out, 2 ** K) * 0.1)
        bits = torch.tensor([[(p >> k) & 1 for k in range(K)] for p in range(2 ** K)], dtype=torch.float32)
        self.register_buffer("pbits", bits)                 # (2^K, K)
    def forward(self, x):                                   # x: (B, n_in) probabilities
        a = x[:, self.conn]                                  # (B, out, K)
        m = a.unsqueeze(2) * self.pbits + (1 - a.unsqueeze(2)) * (1 - self.pbits)
        P = m.prod(-1)                                       # (B, out, 2^K)
        return (P * torch.sigmoid(self.T)).sum(-1)           # expected output bit

def hard_forward(layers, bits):                              # bits: (B, n_in) {0,1} numpy/int
    h = bits
    for conn, table in layers:                               # table: (out, 2^K) {0,1}
        idx = np.zeros((h.shape[0], conn.shape[0]), dtype=np.int64)
        for k in range(K):
            idx |= h[:, conn[:, k]].astype(np.int64) << k
        h = table[np.arange(conn.shape[0])[None, :], idx]
    return h

def compile_model(model):
    layers = []
    for lay in model.layers:
        layers.append((lay.conn.numpy(), (torch.sigmoid(lay.T) > 0.5).int().numpy()))
    return layers

class Net(nn.Module):
    def __init__(self, sizes, rng):
        super().__init__()
        self.layers = nn.ModuleList()
        for n_in, n_out in zip(sizes[:-1], sizes[1:]):
            self.layers.append(SoftLUT(make_layer(n_in, n_out, rng)))
    def forward(self, x):
        for lay in self.layers:
            x = lay(x)
        return x

rng = np.random.default_rng(SEED)
sizes = [64, 512, 256, 100]                                # last layer: 10 classes x 10 bits
net = Net(sizes, rng)
groups = lambda h: h.view(h.shape[0], 10, 10).sum(-1)

opt = torch.optim.Adam(net.parameters(), lr=0.05)
Xt, yt = torch.tensor(Xtr), torch.tensor(ytr)
t0 = time.time()
for epoch in range(60):
    perm = torch.randperm(len(Xt))
    for i in range(0, len(Xt), 128):
        idx = perm[i:i + 128]
        logits = groups(net(Xt[idx])) / 10.0 * 8.0
        loss = nn.functional.cross_entropy(logits, yt[idx])
        opt.zero_grad(); loss.backward(); opt.step()
train_s = time.time() - t0

# soft (training-time) accuracy, then the compiled hard accuracy
with torch.no_grad():
    soft_acc = (groups(net(torch.tensor(Xte))).argmax(1).numpy() == yte).mean()
layers = compile_model(net)
hard_out = hard_forward(layers, Xte.astype(np.int64))
hard_scores = hard_out.reshape(-1, 10, 10).sum(-1)
hard_acc = (hard_scores.argmax(1) == yte).mean()

# exactness: vectorized gather path vs an independent scalar Python evaluation on sampled rows
def scalar_row(bits, layers):
    hb = [int(v) for v in bits]
    for conn, table in layers:
        nxt = []
        for o in range(conn.shape[0]):
            v = 0
            for k in range(K):
                v |= hb[conn[o, k]] << k
            nxt.append(int(table[o, v]))
        hb = nxt
    return hb
vec = hard_forward(layers, Xte.astype(np.int64))
mismatch = 0
for r in range(0, len(Xte), 9):
    if scalar_row(Xte[r], layers) != vec[r].tolist():
        mismatch += 1
checked = len(range(0, len(Xte), 9))

# MLP baseline on the same bits
mlp = MLPClassifier(hidden_layer_sizes=(64,), max_iter=500, random_state=SEED).fit(Xtr, ytr)
mlp_acc = mlp.score(Xte, yte)
mlp_params = sum(c.size for c in mlp.coefs_) + sum(b.size for b in mlp.intercepts_)
lut_bits = sum(t.size for _, t in layers)                  # one bit per table entry

# throughput: numpy reference implementation only (not optimized; not a speed claim)
Xbig = np.tile(Xte.astype(np.int64), (100000 // len(Xte) + 1, 1))[:100000]
t0 = time.perf_counter(); hard_forward(layers, Xbig); lut_s = time.perf_counter() - t0
Xf = Xbig.astype(np.float32)
t0 = time.perf_counter(); mlp.predict_proba(Xf); mlp_s = time.perf_counter() - t0

out = dict(
    dataset="sklearn digits, 64 binary pixels, 10 classes, 70/30 split (n_test=%d)" % len(yte),
    architecture=f"LUT layers {sizes}, K={K} inputs per neuron, table entries {2**K}",
    soft_training_acc=round(float(soft_acc), 4), compiled_hard_acc=round(float(hard_acc), 4),
    mlp_64_acc=round(float(mlp_acc), 4), mlp_params=int(mlp_params), lut_table_bits=int(lut_bits),
    lut_table_bytes=int(lut_bits // 8),
    scalar_vs_vector_rows_checked=checked, scalar_vs_vector_mismatches=int(mismatch),
    lut_rows_per_s_numpy=round(len(Xbig) / lut_s), mlp_rows_per_s_numpy=round(len(Xbig) / mlp_s),
    train_seconds=round(train_s, 1),
)
print(json.dumps(out, indent=1))
json.dump(out, open(f"/home/user/CORETEX/demo/lutnet/results_seed{SEED}.json", "w"), indent=1)
