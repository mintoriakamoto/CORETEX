# Copyright (c) 2026 Jonathan Cook. Table state (purity) vs correctness, per PREREG.md.
import json, numpy as np, torch, torch.nn as nn
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score
from sklearn.neural_network import MLPClassifier
torch.set_num_threads(2)
K = 4
X, y = load_digits(return_X_y=True); B = (X >= 8).astype(np.float32)
SIZES = [64, 512, 256, 100]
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
        return x.view(-1, 10, 10).sum(-1) / 4.0

def hard_path(layers, bits):
    """Return per-layer cell indices and the final bits for each row."""
    h = bits; idxs = []
    for conn, table in layers:
        idx = np.zeros((h.shape[0], conn.shape[0]), dtype=np.int64)
        for k in range(K): idx |= h[:, conn[:, k]] << k
        idxs.append(idx)
        h = table[np.arange(conn.shape[0])[None, :], idx]
    return idxs, h

rows = []
for seed in range(5):
    torch.manual_seed(seed); np.random.seed(seed)
    Xtr, Xte, ytr, yte = train_test_split(B, y, test_size=0.3, stratify=y, random_state=seed)
    net = LUTNet(); opt = torch.optim.Adam(net.parameters(), lr=0.05)
    Xt, yt = torch.tensor(Xtr), torch.tensor(ytr)
    for ep in range(8):
        perm = torch.randperm(len(Xt))
        for i in range(0, len(Xt), 128):
            idx = perm[i:i+128]
            loss = nn.functional.cross_entropy(net(Xt[idx]) * 8.0, yt[idx])
            opt.zero_grad(); loss.backward(); opt.step()
    layers = [(l.conn.numpy(), (torch.sigmoid(l.T) > 0.5).to(torch.uint8).numpy()) for l in net.layers]
    tr_idx, tr_out = hard_path(layers, Xtr.astype(np.int64))
    te_idx, te_out = hard_path(layers, Xte.astype(np.int64))
    tr_scores = tr_out.reshape(-1, 10, 10).sum(-1); te_scores = te_out.reshape(-1, 10, 10).sum(-1)
    pred = te_scores.argmax(1); correct = (pred == yte).astype(int)
    # purity: among training inputs with the same final-output bit pattern, fraction with the same label as the predicted class
    tr_key = [tuple(r) for r in tr_out]
    from collections import defaultdict
    support = defaultdict(lambda: [0, 0])
    for key, lab in zip(tr_key, ytr):
        support[key][1] += 1
        if lab == 0: pass
    lab_by_key = defaultdict(lambda: defaultdict(int))
    for key, lab in zip(tr_key, ytr): lab_by_key[key][lab] += 1
    purity = []; zero = 0
    for r_, key in enumerate(tuple(r) for r in te_out):
        if key not in lab_by_key:
            purity.append(0.0); zero += 1
        else:
            d = lab_by_key[key]; tot = sum(d.values())
            purity.append(d.get(int(pred[r_]), 0) / tot)
    purity = np.array(purity)
    mlp = MLPClassifier(hidden_layer_sizes=(64,), max_iter=300, random_state=seed).fit(Xtr, ytr)
    conf = mlp.predict_proba(Xte).max(1)
    auc_purity = roc_auc_score(correct, purity) if 0 < correct.mean() < 1 else float('nan')
    auc_mlp = roc_auc_score(correct, conf) if 0 < correct.mean() < 1 else float('nan')
    rng = np.random.default_rng(seed); auc_rand = roc_auc_score(correct, rng.random(len(correct)))
    rows.append(dict(seed=seed, lut_acc=round(float(correct.mean()), 4), auc_purity=round(float(auc_purity), 4),
                     auc_mlp_conf=round(float(auc_mlp), 4), auc_random=round(float(auc_rand), 4),
                     zero_support_frac=round(zero / len(yte), 4)))
    print(rows[-1], flush=True)
json.dump(rows, open("/home/user/CORETEX/demo/tablestate/results.json", "w"), indent=1)
ok_seeds = sum(r["auc_purity"] >= 0.65 for r in rows)
beats_rand = all(r["auc_purity"] > r["auc_random"] for r in rows)
print("seeds with AUROC>=0.65:", ok_seeds, "beats random all seeds:", beats_rand, "GATE:", "PASS" if ok_seeds >= 4 and beats_rand else "FAIL")
