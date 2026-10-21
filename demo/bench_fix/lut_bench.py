# Copyright (c) 2026 Jonathan Cook. One script, three tasks, two training methods, fixed seeds.
# method "soft": train on soft probabilities, deploy hard bits (the original method).
# method "ste" : straight-through hard forward; the trained forward IS the compiled forward.
# Usage: python3 lut_bench.py <task: digits|cancer|adult> <method: soft|ste> <seed>
import sys, json, time, pickle, numpy as np, pandas as pd, torch, torch.nn as nn
from sklearn.datasets import load_digits, load_breast_cancer
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
TASK, METHOD, SEED = sys.argv[1], sys.argv[2], int(sys.argv[3])
torch.manual_seed(SEED); np.random.seed(SEED); torch.set_num_threads(2)
K, EPOCHS, BATCH, LR = 4, 8, 128, 0.05
HID = [512, 256] if TASK != "digits" else [512, 256]

def load():
    if TASK == "digits":
        X, y = load_digits(return_X_y=True); return (X >= 8).astype(np.float32), y, 10
    if TASK == "cancer":
        X, y = load_breast_cancer(return_X_y=True)
        parts = [pd.get_dummies(pd.qcut(pd.Series(X[:, i]).rank(method="first"), 8, labels=False)).values for i in range(X.shape[1])]
        return np.concatenate(parts, 1).astype(np.float32), y, 2
    df = pickle.load(open("/tmp/adult.pkl", "rb"))
    y = df["class"].astype(str).str.contains(">50K").astype(int).values
    X = df.drop(columns=["class"]); parts = []
    for c in X.columns:
        s = X[c]
        if pd.api.types.is_numeric_dtype(s):
            q = pd.qcut(s.rank(method="first"), 8, labels=False, duplicates="drop").fillna(0).astype(int)
            parts.append(pd.get_dummies(q).astype(np.uint8).values)
        else:
            parts.append(pd.get_dummies(s.astype(str)).astype(np.uint8).values)
    return np.concatenate(parts, 1).astype(np.float32), y, 2

B, y, NC = load()
Xtr, Xte, ytr, yte = train_test_split(B, y, test_size=0.3, stratify=y, random_state=SEED)
SIZES = [B.shape[1]] + HID + [NC * 20]
GROUP = 20
bits_p = torch.tensor([[(p >> k) & 1 for k in range(K)] for p in range(2 ** K)], dtype=torch.float32)

class LUTLayer(nn.Module):
    def __init__(self, n_in, n_out):
        super().__init__()
        self.register_buffer("conn", torch.stack([torch.randperm(n_in)[:K] for _ in range(n_out)]))
        self.T = nn.Parameter(torch.randn(n_out, 2 ** K) * 0.1)
    def soft(self, x):
        a = x[:, self.conn]
        m = a.unsqueeze(2) * bits_p + (1 - a.unsqueeze(2)) * (1 - bits_p)
        return (m.prod(-1) * torch.sigmoid(self.T)).sum(-1)
    def forward(self, x):
        if METHOD == "soft":
            return self.soft(x)
        s = self.soft(x)
        if METHOD == "anneal":
            a = ANNEAL[0]
            hard = (s.detach() > 0.5).float()
            return (1 - a) * s + a * (hard + s - s.detach())
        hard = (s.detach() > 0.5).float()
        return hard + s - s.detach()

class Net(nn.Module):
    def __init__(self):
        super().__init__()
        self.layers = nn.ModuleList([LUTLayer(a, b) for a, b in zip(SIZES[:-1], SIZES[1:])])
    def forward(self, x):
        for l in self.layers: x = l(x)
        return x.view(-1, NC, GROUP).sum(-1) / 4.0

def hard_forward(layers, bits):
    h = bits
    for conn, table in layers:
        idx = np.zeros((h.shape[0], conn.shape[0]), dtype=np.int64)
        for k in range(K): idx |= h[:, conn[:, k]] << k
        h = table[np.arange(conn.shape[0])[None, :], idx]
    return h

ANNEAL = [0.0]
net = Net(); opt = torch.optim.Adam(net.parameters(), lr=LR)
Xt, yt = torch.tensor(Xtr), torch.tensor(ytr)
t0 = time.time()
for ep in range(EPOCHS):
    ANNEAL[0] = ep / max(1, EPOCHS - 1)
    perm = torch.randperm(len(Xt))
    for i in range(0, len(Xt), BATCH):
        idx = perm[i:i + BATCH]
        loss = nn.functional.cross_entropy(net(Xt[idx]) * 8.0, yt[idx])
        opt.zero_grad(); loss.backward(); opt.step()
train_s = time.time() - t0
with torch.no_grad():
    trained_fwd_acc = float((net(torch.tensor(Xte)).argmax(1).numpy() == yte).mean())
layers = [(l.conn.numpy(), (torch.sigmoid(l.T) > 0.5).to(torch.uint8).numpy()) for l in net.layers]
hard_out = hard_forward(layers, Xte.astype(np.int64)).reshape(-1, NC, GROUP).sum(-1)
compiled_acc = float((hard_out.argmax(1) == yte).mean())
vec = hard_forward(layers, Xte.astype(np.int64))
mism = 0
for r in range(0, len(Xte), max(1, len(Xte) // 60)):
    hb = [int(v) for v in Xte[r]]
    for conn, table in layers:
        nxt = []
        for o in range(conn.shape[0]):
            v = 0
            for k in range(K): v |= hb[conn[o, k]] << k
            nxt.append(int(table[o, v]))
        hb = nxt
    mism += int(hb != vec[r].tolist())

lr = LogisticRegression(max_iter=3000).fit(Xtr, ytr)
mlp = MLPClassifier(hidden_layer_sizes=(64,), max_iter=200, random_state=SEED).fit(Xtr, ytr)
out = dict(task=TASK, method=METHOD, seed=SEED, n_test=int(len(yte)), bits=int(B.shape[1]),
           majority=round(float(np.bincount(yte).max() / len(yte)), 4),
           trained_forward_acc=round(trained_fwd_acc, 4), compiled_acc=round(compiled_acc, 4),
           logistic_acc=round(float(lr.score(Xte, yte)), 4), mlp64_acc=round(float(mlp.score(Xte, yte)), 4),
           table_bytes=int(sum(t.size for _, t in layers) // 8), mismatches=mism, checked=60, train_s=round(train_s, 1))
print(json.dumps(out))
with open("/home/user/CORETEX/demo/bench_fix/results.jsonl", "a") as f:
    f.write(json.dumps(out) + "\n")
