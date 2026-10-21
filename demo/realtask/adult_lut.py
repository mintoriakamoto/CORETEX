# Copyright (c) 2026 Jonathan Cook. Real task: UCI Adult income (fetched via OpenML), mixed features.
# Compares a compiled LUT network against logistic regression and an MLP on the same binary inputs.
import sys, json, time, pickle, numpy as np, pandas as pd, torch, torch.nn as nn
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.model_selection import train_test_split
SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 0
torch.manual_seed(SEED); np.random.seed(SEED); torch.set_num_threads(4)
K, EPOCHS, BATCH, LR = 4, 12, 256, 0.05

df = pickle.load(open("/tmp/adult.pkl", "rb"))
y = (df["class"].astype(str).str.contains(">50K")).astype(int).values
X = df.drop(columns=["class"])
parts = []
for c in X.columns:
    s = X[c]
    if pd.api.types.is_numeric_dtype(s):
        q = pd.qcut(s.rank(method="first"), 8, labels=False, duplicates="drop").fillna(0).astype(int)
        parts.append(pd.get_dummies(q, prefix=c).astype(np.uint8))
    else:
        parts.append(pd.get_dummies(s.astype(str), prefix=c).astype(np.uint8))
B = pd.concat(parts, axis=1).values.astype(np.float32)
Xtr, Xte, ytr, yte = train_test_split(B, y, test_size=0.3, stratify=y, random_state=SEED)
N_IN = Xtr.shape[1]
SIZES = [N_IN, 1024, 512, 100]      # last: 2 classes x 50 bits

bits_p = torch.tensor([[(p >> k) & 1 for k in range(K)] for p in range(2 ** K)], dtype=torch.float32)
class SoftLUT(nn.Module):
    def __init__(self, n_in, n_out):
        super().__init__()
        self.register_buffer("conn", torch.stack([torch.randperm(n_in)[:K] for _ in range(n_out)]))
        self.T = nn.Parameter(torch.randn(n_out, 2 ** K) * 0.1)
    def forward(self, x):
        a = x[:, self.conn]
        m = a.unsqueeze(2) * bits_p + (1 - a.unsqueeze(2)) * (1 - bits_p)
        return (m.prod(-1) * torch.sigmoid(self.T)).sum(-1)
class LUTNet(nn.Module):
    def __init__(self):
        super().__init__()
        self.layers = nn.ModuleList([SoftLUT(a, b) for a, b in zip(SIZES[:-1], SIZES[1:])])
    def forward(self, x):
        for l in self.layers: x = l(x)
        return x.view(-1, 2, 50).sum(-1) / 5.0

def hard_forward(layers, bits):
    h = bits
    for conn, table in layers:
        idx = np.zeros((h.shape[0], conn.shape[0]), dtype=np.int64)
        for k in range(K): idx |= h[:, conn[:, k]] << k
        h = table[np.arange(conn.shape[0])[None, :], idx]
    return h

Xt, yt = torch.tensor(Xtr), torch.tensor(ytr)
lut = LUTNet(); opt = torch.optim.Adam(lut.parameters(), lr=LR)
t0 = time.time()
for ep in range(EPOCHS):
    perm = torch.randperm(len(Xt))
    for i in range(0, len(Xt), BATCH):
        idx = perm[i:i + BATCH]
        loss = nn.functional.cross_entropy(lut(Xt[idx]) * 8.0, yt[idx])
        opt.zero_grad(); loss.backward(); opt.step()
lut_s = time.time() - t0
with torch.no_grad():
    soft_acc = float((lut(torch.tensor(Xte)).argmax(1).numpy() == yte).mean())
layers = [(l.conn.numpy(), (torch.sigmoid(l.T) > 0.5).to(torch.uint8).numpy()) for l in lut.layers]
hard = hard_forward(layers, Xte.astype(np.int64)).reshape(-1, 2, 50).sum(-1)
compiled_acc = float((hard.argmax(1) == yte).mean())
vec = hard_forward(layers, Xte.astype(np.int64))
samp = range(0, len(Xte), 40); mism = 0
for r in samp:
    hb = [int(v) for v in Xte[r]]
    for conn, table in layers:
        nxt = []
        for o in range(conn.shape[0]):
            v = 0
            for k in range(K): v |= hb[conn[o, k]] << k
            nxt.append(int(table[o, v]))
        hb = nxt
    mism += int(hb != vec[r].tolist())

lr = LogisticRegression(max_iter=2000).fit(Xtr, ytr); lr_acc = float(lr.score(Xte, yte))
mlp = MLPClassifier(hidden_layer_sizes=(64,), max_iter=60, random_state=SEED).fit(Xtr, ytr)
mlp_acc = float(mlp.score(Xte, yte)); mlp_params = int(sum(c.size for c in mlp.coefs_) + sum(b.size for b in mlp.intercepts_))

out = dict(seed=SEED, task="UCI Adult income (OpenML 'adult' v2), 30% test, binary bits=%d" % N_IN,
           base_rate_positive=round(float(y.mean()), 4), soft_lut_acc=round(soft_acc, 4),
           compiled_lut_acc=round(compiled_acc, 4), logistic_acc=round(lr_acc, 4), mlp64_acc=round(mlp_acc, 4),
           mlp_params=mlp_params, lut_table_bytes=int(sum(t.size for _, t in layers) // 8),
           scalar_vs_vector_checked=len(samp), scalar_vs_vector_mismatches=mism, lut_train_s=round(lut_s, 1))
print(json.dumps(out, indent=1))
json.dump(out, open(f"/home/user/CORETEX/demo/realtask/adult_seed{SEED}.json", "w"), indent=1)
