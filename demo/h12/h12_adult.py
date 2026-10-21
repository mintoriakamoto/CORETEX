# Copyright (c) 2026 Jonathan Cook. H12 on Adult income, pre-registered in PREREG_adult.md.
import json, pickle, numpy as np, pandas as pd, torch, torch.nn as nn
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
torch.set_num_threads(2)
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
B = np.concatenate(parts, 1).astype(np.float32)

class Quant3(nn.Module):
    def __init__(self, n, alpha=10.0):
        super().__init__()
        self.t1 = nn.Parameter(torch.full((n,), -0.5)); self.t2 = nn.Parameter(torch.full((n,), 0.5)); self.alpha = alpha
    def forward(self, z):
        h = (z >= self.t1).float() + (z >= self.t2).float()
        soft = torch.sigmoid(self.alpha * (z - self.t1)) + torch.sigmoid(self.alpha * (z - self.t2))
        return h + (soft - soft.detach())
    def hard(self, z): return (z >= self.t1).float() + (z >= self.t2).float()

class Net(nn.Module):
    def __init__(self, n_in, n_h=64, n_out=2):
        super().__init__()
        self.l1 = nn.Linear(n_in, n_h); self.q = Quant3(n_h); self.l2 = nn.Linear(n_h, n_out)
    def forward(self, x): return self.l2(self.q(self.l1(x)))

base = {}
for line in open("/home/user/CORETEX/demo/bench_fix/results.jsonl"):
    r = json.loads(line)
    if r["task"] == "adult" and r["method"] == "soft":
        base[r["seed"]] = r["compiled_acc"]

rows = []
for seed in range(5):
    torch.manual_seed(seed); np.random.seed(seed)
    Xtr, Xte, ytr, yte = train_test_split(B, y, test_size=0.3, stratify=y, random_state=seed)
    net = Net(B.shape[1]); opt = torch.optim.Adam(net.parameters(), lr=0.01)
    Xt, yt = torch.tensor(Xtr), torch.tensor(ytr)
    for ep in range(60):
        perm = torch.randperm(len(Xt))
        for i in range(0, len(Xt), 256):
            idx = perm[i:i+256]
            loss = nn.functional.cross_entropy(net(Xt[idx]), yt[idx])
            opt.zero_grad(); loss.backward(); opt.step()
    with torch.no_grad():
        z = net.l1(torch.tensor(Xte))
        logits = net.l2(net.q.hard(z))
        acc = float((logits.argmax(1).numpy() == yte).mean())
        zn = z.numpy(); t1 = net.q.t1.numpy(); t2 = net.q.t2.numpy()
        W2 = net.l2.weight.numpy(); b2 = net.l2.bias.numpy()
        mism = 0; checked = 0
        for r_ in range(0, len(Xte), 40):
            checked += 1
            hv = (zn[r_] >= t1).astype(np.float32) + (zn[r_] >= t2).astype(np.float32)
            mism += int(np.argmax(W2 @ hv + b2) != int(logits[r_].argmax()))
    lr = LogisticRegression(max_iter=3000).fit(Xtr, ytr)
    mlp = MLPClassifier(hidden_layer_sizes=(64,), max_iter=200, random_state=seed).fit(Xtr, ytr)
    rows.append(dict(seed=seed, h12_acc=round(acc, 4), soft_lut_acc=round(base.get(seed, float('nan')), 4),
                     majority=round(float(np.bincount(yte).max() / len(yte)), 4),
                     logistic=round(float(lr.score(Xte, yte)), 4), mlp64=round(float(mlp.score(Xte, yte)), 4),
                     mismatches=mism, checked=checked))
    print(rows[-1], flush=True)
json.dump(rows, open("/home/user/CORETEX/demo/h12/results_adult.json", "w"), indent=1)
diff = [r["h12_acc"] - r["soft_lut_acc"] for r in rows]
print("per-seed diff vs soft LUT:", [round(d*100, 2) for d in diff])
print("GATE:", "PASS" if all(d >= 0 for d in diff) and all(r["mismatches"] == 0 for r in rows) else "FAIL")
