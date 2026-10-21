# Copyright (c) 2026 Jonathan Cook. CIFAR-10 LUT network vs MLP, equal training budget, torch CPU.
# Usage: python3 demo/lutnet/cifar_lut.py <seed> <data_dir>
import sys, time, pickle, json, numpy as np, torch, torch.nn as nn
SEED = int(sys.argv[1]); DATA = sys.argv[2]
torch.manual_seed(SEED); np.random.seed(SEED); torch.set_num_threads(4)
K, EPOCHS, BATCH, LR = 4, 8, 256, 0.05
SIZES = [1024, 4096, 2048, 1000]                 # last layer: 10 classes x 100 bits

def load(split):
    xs, ys = [], []
    files = [f"{DATA}/data_batch_{i}" for i in range(1, 6)] if split == "train" else [f"{DATA}/test_batch"]
    for f in files:
        d = pickle.load(open(f, "rb"), encoding="bytes")
        xs.append(d[b"data"]); ys += d[b"labels"]
    x = np.concatenate(xs).reshape(-1, 3, 32, 32).astype(np.float32)
    g = 0.299 * x[:, 0] + 0.587 * x[:, 1] + 0.114 * x[:, 2]      # grayscale 32x32
    g = g.reshape(len(g), -1)
    bits = (g >= g.mean(1, keepdims=True)).astype(np.float32)     # 1024 binary pixels
    return bits, np.array(ys)

Xtr, ytr = load("train"); Xte, yte = load("test")
print(f"data: train {Xtr.shape} test {Xte.shape}", flush=True)

bits_p = torch.tensor([[(p >> k) & 1 for k in range(K)] for p in range(2 ** K)], dtype=torch.float32)

class SoftLUT(nn.Module):
    def __init__(self, n_in, n_out):
        super().__init__()
        conn = torch.stack([torch.randperm(n_in)[:K] for _ in range(n_out)])
        self.register_buffer("conn", conn)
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
        return x.view(-1, 10, 100).sum(-1) / 10.0

def hard_forward(layers, bits):                    # bits: (B, n_in) int64; layers: [(conn, table uint8)]
    h = bits
    for conn, table in layers:
        idx = np.zeros((h.shape[0], conn.shape[0]), dtype=np.int64)
        for k in range(K):
            idx |= h[:, conn[:, k]] << k
        h = table[np.arange(conn.shape[0])[None, :], idx]
    return h

def train(model, Xt, yt, fwd, lr):
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    for ep in range(EPOCHS):
        perm = torch.randperm(len(Xt))
        for i in range(0, len(Xt), BATCH):
            idx = perm[i:i + BATCH]
            loss = nn.functional.cross_entropy(fwd(model, Xt[idx]) * 8.0, yt[idx])
            opt.zero_grad(); loss.backward(); opt.step()
        print(f"lut epoch {ep + 1}/{EPOCHS} loss {loss.item():.4f} t={time.time() - t0:.0f}s", flush=True)
    return model

Xt, yt = torch.tensor(Xtr), torch.tensor(ytr)
t0 = time.time()
lut = train(LUTNet(), Xt, yt, lambda m, x: m(x), LR)
lut_train_s = time.time() - t0
with torch.no_grad():
    soft_acc = (lut(torch.tensor(Xte)).argmax(1).numpy() == yte).mean()
layers = []
for l in lut.layers:
    layers.append((l.conn.numpy(), (torch.sigmoid(l.T) > 0.5).to(torch.uint8).numpy()))
hard = hard_forward(layers, Xte.astype(np.int64)).reshape(-1, 10, 100).sum(-1)
hard_acc = (hard.argmax(1) == yte).mean()

class MLP(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(1024, 512), nn.ReLU(), nn.Linear(512, 1000), nn.ReLU(), nn.Linear(1000, 10))
    def forward(self, x): return self.net(x)
mlp = MLP()
t0 = time.time()
opt = torch.optim.Adam(mlp.parameters(), lr=1e-3)
for ep in range(EPOCHS):
    perm = torch.randperm(len(Xt))
    for i in range(0, len(Xt), BATCH):
        idx = perm[i:i + BATCH]
        loss = nn.functional.cross_entropy(mlp(Xt[idx]), yt[idx])
        opt.zero_grad(); loss.backward(); opt.step()
    print(f"mlp epoch {ep + 1}/{EPOCHS} loss {loss.item():.4f} t={time.time() - t0:.0f}s", flush=True)
mlp_train_s = time.time() - t0
with torch.no_grad():
    mlp_acc = (mlp(torch.tensor(Xte)).argmax(1).numpy() == yte).mean()
mlp_params = sum(p.numel() for p in mlp.parameters())
lut_bytes = sum(t.size for _, t in layers) // 8

# exactness: scalar evaluation vs vectorized, sampled rows
def scalar_row(bits):
    hb = [int(v) for v in bits]
    for conn, table in layers:
        nxt = []
        for o in range(conn.shape[0]):
            v = 0
            for k in range(K): v |= hb[conn[o, k]] << k
            nxt.append(int(table[o, v]))
        hb = nxt
    return hb
vec = hard_forward(layers, Xte.astype(np.int64))
samp = range(0, len(Xte), 50)
mism = sum(scalar_row(Xte[r]) != vec[r].tolist() for r in samp)

# speed: same torch CPU, batch 4096, repeated, best of 5
Xs = torch.tensor(np.tile(Xte, (4, 1))[:4096])
def bench(fn):
    fn(); best = 1e9
    for _ in range(5):
        t0 = time.perf_counter(); fn(); best = min(best, time.perf_counter() - t0)
    return 4096 / best
with torch.no_grad():
    mlp_rps = bench(lambda: mlp(Xs))
    lut_rps = bench(lambda: hard_forward(layers, Xs.numpy().astype(np.int64)))

out = dict(seed=SEED, soft_lut_acc=round(float(soft_acc), 4), compiled_lut_acc=round(float(hard_acc), 4),
           mlp_acc=round(float(mlp_acc), 4), mlp_params=int(mlp_params), lut_table_bytes=int(lut_bytes),
           scalar_vs_vector_checked=len(samp), scalar_vs_vector_mismatches=int(mism),
           mlp_rows_per_s_torch_cpu=round(mlp_rps), lut_rows_per_s_numpy_gather=round(lut_rps),
           lut_train_s=round(lut_train_s, 1), mlp_train_s=round(mlp_train_s, 1), epochs=EPOCHS, sizes=SIZES, K=K)
print(json.dumps(out, indent=1), flush=True)
json.dump(out, open(f"/home/user/CORETEX/demo/lutnet/cifar_seed{SEED}.json", "w"), indent=1)
