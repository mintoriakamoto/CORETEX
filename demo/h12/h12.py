# Copyright (c) 2026 Jonathan Cook. H12: learned 3-level thresholds on hidden units (digits), 5 seeds.
import json, numpy as np, torch, torch.nn as nn
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
X, y = load_digits(return_X_y=True); B = (X >= 8).astype(np.float32)
torch.set_num_threads(2)

class Quant3(nn.Module):
    def __init__(self, n, alpha=10.0):
        super().__init__()
        self.t1 = nn.Parameter(torch.full((n,), -0.5)); self.t2 = nn.Parameter(torch.full((n,), 0.5)); self.alpha = alpha
    def forward(self, z):
        h = (z >= self.t1).float() + (z >= self.t2).float()
        soft = torch.sigmoid(self.alpha * (z - self.t1)) + torch.sigmoid(self.alpha * (z - self.t2))
        return h + (soft - soft.detach())
    def hard(self, z):
        return (z >= self.t1).float() + (z >= self.t2).float()

class Net(nn.Module):
    def __init__(self, n_in=64, n_h=64, n_out=10):
        super().__init__()
        self.l1 = nn.Linear(n_in, n_h); self.q = Quant3(n_h); self.l2 = nn.Linear(n_h, n_out)
    def forward(self, x): return self.l2(self.q(self.l1(x)))

base = {}
for r in json.load(open("/home/user/CORETEX/demo/bench_fix/results.jsonl".replace(".jsonl", ".jsonl"))) if False else []:
    pass
for line in open("/home/user/CORETEX/demo/bench_fix/results.jsonl"):
    r = json.loads(line)
    if r["task"] == "digits" and r["method"] == "soft":
        base[r["seed"]] = r["compiled_acc"]

rows = []
for seed in range(5):
    torch.manual_seed(seed); np.random.seed(seed)
    Xtr, Xte, ytr, yte = train_test_split(B, y, test_size=0.3, stratify=y, random_state=seed)
    net = Net(); opt = torch.optim.Adam(net.parameters(), lr=0.01)
    Xt, yt = torch.tensor(Xtr), torch.tensor(ytr)
    for ep in range(60):
        perm = torch.randperm(len(Xt))
        for i in range(0, len(Xt), 128):
            idx = perm[i:i+128]
            loss = nn.functional.cross_entropy(net(Xt[idx]), yt[idx])
            opt.zero_grad(); loss.backward(); opt.step()
    with torch.no_grad():
        Xte_t = torch.tensor(Xte)
        z = net.l1(Xte_t)
        logits_train_fwd = net.l2(net.q.hard(z))
        acc = float((logits_train_fwd.argmax(1).numpy() == yte).mean())
        zn = z.numpy(); t1 = net.q.t1.numpy(); t2 = net.q.t2.numpy()
        W2 = net.l2.weight.numpy(); b2 = net.l2.bias.numpy()
        mism = 0; checked = 0
        for r_ in range(0, len(Xte), 10):
            checked += 1
            hv = (zn[r_] >= t1).astype(np.float32) + (zn[r_] >= t2).astype(np.float32)
            lg = W2 @ hv + b2
            mism += int(np.argmax(lg) != int(logits_train_fwd[r_].argmax()))
    mlp = MLPClassifier(hidden_layer_sizes=(64,), max_iter=300, random_state=seed).fit(Xtr, ytr)
    rows.append(dict(seed=seed, h12_k3_acc=round(acc, 4), soft_binary_lut_acc=round(base.get(seed, float('nan')), 4),
                     mlp64_acc=round(float(mlp.score(Xte, yte)), 4), mismatches=mism, checked=checked))
    print(rows[-1], flush=True)
json.dump(rows, open("/home/user/CORETEX/demo/h12/results.json", "w"), indent=1)
pa = [r["h12_k3_acc"] - r["soft_binary_lut_acc"] for r in rows]
print("per-seed diff vs soft LUT:", [round(x*100, 2) for x in pa], "mean", round(float(np.mean(pa))*100, 2))
print("GATE:", "PASS" if all(x >= 0 for x in pa) and all(r["mismatches"] == 0 for r in rows) else "FAIL")
