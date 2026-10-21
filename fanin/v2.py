# Copyright (c) 2026 Jonathan Cook. Per PREREG_v2.md. Reuses QAT training from qat.py.
import json, numpy as np, torch
from qat_defs import QATNet, S, B, y, neuron_tables, eval_tables
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
import torch.nn as nn
def run(seed):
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
    mask = net.h.mask.numpy(); Xi = Xte.astype(np.int64)
    def predict(bh_):
        hid = eval_tables(neuron_tables(Wh, bh_, mask), Xi, 128)
        return (hid.astype(np.int64) @ Wo.T + bo).argmax(1), hid
    pred_clean, hid_clean = predict(bh)
    hid_float = ((Xte.astype(np.float64) @ (Wh / S).T + bh / S) >= 0).astype(np.uint8)
    pred_float = (hid_float.astype(np.float64) @ (Wo / S).T + bo / S).argmax(1)
    records = [dict(label=int(yte[i]), hid_float=hid_float[i].tolist(), hid_int=hid_clean[i].tolist(),
                    pred_int=int(pred_clean[i]), pred_float=int(pred_float[i])) for i in range(len(yte))]
    n = len(yte); dis = float((pred_clean != pred_float).sum())
    must = {}
    for f in [0.01, 0.05, 0.10]:
        r = np.random.default_rng(1000 + seed); k = max(1, int(round(f * 128)))
        bad = bh.copy(); idx = r.choice(128, k, replace=False)
        bad[idx] = -bad[idx] - 1     # corrupt the chosen neurons' thresholds
        pb, _ = predict(bad)
        must[str(f)] = float((pb != pred_clean).mean())
    return dict(seed=seed, n_test=n, disagreements=int(dis), disagreement=dis / n,
                upper95_bound=min(1.0, 3.0 / n) if dis == 0 else None,
                mustfail=must, mlp64=float(MLPClassifier(hidden_layer_sizes=(64,), max_iter=300, random_state=seed).fit(Xtr, ytr).score(Xte, yte)),
                int_acc=float((pred_clean == yte).mean())), records
out, allrec = [], {}
for s in range(5):
    row, rec = run(s); out.append(row); allrec[s] = rec
    print({k: row[k] for k in ["seed","disagreements","n_test","mustfail","int_acc","mlp64"]}, flush=True)
json.dump(out, open("v2_results.json", "w"), indent=1)
json.dump({str(k): v for k, v in allrec.items()}, open("v2_per_input.json", "w"))
ok_dis = all(r["disagreement"] <= 0.01 for r in out)
ok_must = all(r["mustfail"]["0.05"] > 0 for r in out)
print("disagreement <=1% all seeds:", ok_dis, " must-fail at 5% detects all seeds:", ok_must)
print("GATE:", "PASS" if (ok_dis and ok_must) else "FAIL")
