# Copyright (c) 2026 Jonathan Cook. QAT fan-in network per PREREG_qat.md.
import json, numpy as np, torch, torch.nn as nn
from fanin_core import X, B, y, K, sparse_mask, FanIn, neuron_tables, eval_tables
from sklearn.model_selection import train_test_split

from sklearn.neural_network import MLPClassifier
S = 64
class QATLayer(FanIn):
    def forward(self, x):
        W = self.W * self.mask
        Wq = W + ((torch.round(W * S) / S) - W).detach()     # straight-through: forward uses integer-rounded weights
        bq = self.b + ((torch.round(self.b * S) / S) - self.b).detach()
        return x @ Wq.T + bq
class QATNet(nn.Module):
    def __init__(self, rng):
        super().__init__()
        self.h = QATLayer(sparse_mask(128, 64, rng), 128); self.o = QATLayer(sparse_mask(10, 128, rng), 10)
    def forward(self, x):
        z = self.h(x)
        hard = (z >= 0).float()
        soft = torch.sigmoid(8 * z)
        hv = soft + (hard - soft).detach()                    # straight-through hard threshold
        return self.o(hv)
rows = []
for seed in range(5):
    rng = np.random.default_rng(seed); torch.manual_seed(seed)
    Xtr, Xte, ytr, yte = train_test_split(B, y, test_size=0.3, stratify=y, random_state=seed)
    net = QATNet(rng); opt = torch.optim.Adam(net.parameters(), lr=0.01)
    Xt, yt = torch.tensor(Xtr), torch.tensor(ytr)
    for ep in range(80):
        perm = torch.randperm(len(Xt))
        for i in range(0, len(Xt), 128):
            idx = perm[i:i+128]; loss = nn.functional.cross_entropy(net(Xt[idx]), yt[idx])
            opt.zero_grad(); loss.backward(); opt.step()
    Wh = np.round((net.h.W * net.h.mask).detach().numpy() * S).astype(np.int64); bh = np.round(net.h.b.detach().numpy() * S).astype(np.int64)
    Wo = np.round((net.o.W * net.o.mask).detach().numpy() * S).astype(np.int64); bo = np.round(net.o.b.detach().numpy() * S).astype(np.int64)
    ht = neuron_tables(Wh, bh, net.h.mask.numpy())
    hid_int = eval_tables(ht, Xte.astype(np.int64), 128)
    hid_float = ((Xte.astype(np.float64) @ (Wh / S).T + bh / S) >= 0).astype(np.uint8)
    pred_int = (hid_int.astype(np.int64) @ Wo.T + bo).argmax(1)
    pred_float = (hid_float.astype(np.float64) @ (Wo / S).T + bo / S).argmax(1)
    dis = float((pred_int != pred_float).mean())
    # must-fail: flip one neuron's bias sign in the integer tables; disagreement must exceed 1%
    bh_bad = bh.copy(); bh_bad[0] = -bh_bad[0]
    hid_bad = eval_tables(neuron_tables(Wh, bh_bad, net.h.mask.numpy()), Xte.astype(np.int64), 128)
    pred_bad = (hid_bad.astype(np.int64) @ Wo.T + bo).argmax(1)
    mustfail = float((pred_bad != pred_float).mean())
    mlp = MLPClassifier(hidden_layer_sizes=(64,), max_iter=300, random_state=seed).fit(Xtr, ytr)
    rows.append(dict(seed=seed, qat_int_acc=round(float((pred_int == yte).mean()), 4),
                     mlp64_acc=round(float(mlp.score(Xte, yte)), 4), prediction_disagreement=round(dis, 5),
                     mustfail_disagreement=round(mustfail, 5)))
    print(rows[-1], flush=True)
json.dump(rows, open("qat_results.json", "w"), indent=1)
ok_a = all(r["prediction_disagreement"] <= 0.01 for r in rows)
gap = [r["qat_int_acc"] - r["mlp64_acc"] for r in rows]
ok_b = np.mean(gap) >= -0.03
ok_c = all(r["mustfail_disagreement"] > 0.01 for r in rows)
print("a disagreement<=1% all seeds:", ok_a, " b mean gap>=-3pt:", ok_b, " c must-fail:", ok_c, " mean gap:", round(float(np.mean(gap))*100, 2))
print("GATE:", "PASS" if (ok_a and ok_b and ok_c) else "FAIL")
