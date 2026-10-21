# Copyright (c) 2026 Jonathan Cook. Ternary output logits for H12 (digits), per PREREG_ternary_logit.md.
import json, numpy as np, torch, torch.nn as nn
from sklearn.model_selection import train_test_split
src = open("/home/user/CORETEX/demo/h12/h12.py").read().split("base = {}")[0]
ns = {}; exec(src, ns); Net, B, y = ns["Net"], ns["B"], ns["y"]
torch.set_num_threads(2)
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
        Ltr = net(Xt).numpy(); Lte = net(torch.tensor(Xte)).numpy()
    # per-class two thresholds from training logits: -1 below a, 0 in [a,b), +1 at/above b (terciles)
    a = np.quantile(Ltr, 1/3, axis=0); b = np.quantile(Ltr, 2/3, axis=0)
    def tern(L):
        return (L >= b).astype(int) - (L < a).astype(int)
    fl_pred = Lte.argmax(1); tr_pred = tern(Lte).argmax(1)   # argmax breaks ties at lowest index
    fl_acc = float((fl_pred == yte).mean()); tr_acc = float((tr_pred == yte).mean())
    rows.append(dict(seed=seed, float_acc=round(fl_acc, 4), ternary_acc=round(tr_acc, 4),
                     delta_points=round((tr_acc - fl_acc) * 100, 2), argmax_disagreements=int((fl_pred != tr_pred).sum()), n_test=int(len(yte))))
    print(rows[-1], flush=True)
json.dump(rows, open("/home/user/CORETEX/demo/h12/results_ternary_logit.json", "w"), indent=1)
worst = min(r["delta_points"] for r in rows)
print("worst delta:", worst, "GATE:", "PASS" if worst >= -2.0 else "FAIL")
