# Copyright (c) 2026 Jonathan Cook. Integerization of H12 (digits), per PREREG_integer.md.
import json, numpy as np, torch, torch.nn as nn
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
import importlib.util
spec = importlib.util.spec_from_file_location("h12", "/home/user/CORETEX/demo/h12/h12.py")
src = open("/home/user/CORETEX/demo/h12/h12.py").read().split("base = {}")[0]
ns = {}; exec(src, ns)
Net, B, y = ns["Net"], ns["B"], ns["y"]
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
        W1 = net.l1.weight.numpy().astype(np.float64); b1 = net.l1.bias.numpy().astype(np.float64)
        t1 = net.q.t1.numpy().astype(np.float64); t2 = net.q.t2.numpy().astype(np.float64)
        W2 = net.l2.weight.numpy().astype(np.float64); b2 = net.l2.bias.numpy().astype(np.float64)
        Xte64 = Xte.astype(np.float64)
        # float hard forward
        z = Xte64 @ W1.T + b1
        h = (z >= t1).astype(np.float64) + (z >= t2).astype(np.float64)
        float_pred = (h @ W2.T + b2).argmax(1)
        float_acc = float((float_pred == yte).mean())
        # integerize with a common scale S so thresholds and pre-activations share one grid
        S1 = 127.0 / max(np.abs(W1).max(), np.abs(b1).max(), np.abs(t1).max(), np.abs(t2).max())
        Wq = np.round(W1 * S1).astype(np.int64); bq = np.round(b1 * S1).astype(np.int64)
        t1q = np.round(t1 * S1).astype(np.int64); t2q = np.round(t2 * S1).astype(np.int64)
        S2 = 127.0 / max(np.abs(W2).max(), np.abs(b2).max())
        W2q = np.round(W2 * S2).astype(np.int64); b2q = np.round(b2 * S2).astype(np.int64)
        Xi = Xte.astype(np.int64)
        zi = Xi @ Wq.T + bq                       # exact integers
        hi = (zi >= t1q).astype(np.int64) + (zi >= t2q).astype(np.int64)
        int_pred = (hi @ W2q.T + b2q).argmax(1)
        int_acc = float((int_pred == yte).mean())
        disagree = int((int_pred != float_pred).sum())
    rows.append(dict(seed=seed, float_acc=round(float_acc, 4), int_acc=round(int_acc, 4),
                     delta_points=round((int_acc - float_acc) * 100, 2), int_vs_float_disagreements=disagree, n_test=int(len(yte)),
                     max_int_abs=int(max(np.abs(zi).max(), np.abs(W2q).max())) ))
    print(rows[-1], flush=True)
json.dump(rows, open("/home/user/CORETEX/demo/h12/results_int.json", "w"), indent=1)
worst = min(r["delta_points"] for r in rows)
print("worst delta (points):", worst, "GATE:", "PASS" if worst >= -1.0 else "FAIL")
