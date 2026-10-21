# Copyright (c) 2026 Jonathan Cook. Genetic search over hard LUT network bits and wiring (H11).
import sys, json, time, numpy as np
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
SEED = int(sys.argv[1]); POP, GENS, K = 60, 400, 4
rng = np.random.default_rng(SEED)
X, y = load_digits(return_X_y=True); B = (X >= 8).astype(np.uint8)
Xtr, Xte, ytr, yte = train_test_split(B, y, test_size=0.3, stratify=y, random_state=SEED)
Xfit, Xval, yfit, yval = train_test_split(Xtr, ytr, test_size=0.2, stratify=ytr, random_state=SEED)
SIZES = [64, 512, 256, 100]

def random_genome():
    g = []
    for a, b in zip(SIZES[:-1], SIZES[1:]):
        wires = np.stack([rng.choice(a, K, replace=False) for _ in range(b)]).astype(np.int32)
        tables = rng.integers(0, 2, size=(b, 2 ** K), dtype=np.uint8)
        g.append([wires, tables])
    return g

def forward(g, bits):
    h = bits
    for wires, tables in g:
        idx = np.zeros((h.shape[0], wires.shape[0]), dtype=np.int64)
        for k in range(K): idx |= h[:, wires[:, k]].astype(np.int64) << k
        h = tables[np.arange(wires.shape[0])[None, :], idx]
    return h

def acc(g, Xs, ys):
    scores = forward(g, Xs).reshape(-1, 10, 10).sum(-1)
    return float((scores.argmax(1) == ys).mean())

def crossover(a, b):
    child = []
    for (wa, ta), (wb, tb) in zip(a, b):
        mask = rng.random(wa.shape[0]) < 0.5
        w = np.where(mask[:, None], wa, wb).copy()
        t = np.where(mask[:, None], ta, tb).copy()
        child.append([w, t])
    return child

def mutate(g):
    for i, (w, t) in enumerate(g):
        flip = rng.random(t.shape) < 0.002
        t ^= flip.astype(np.uint8)
        rew = rng.random(w.shape) < 0.01
        w[rew] = rng.integers(0, SIZES[i], size=int(rew.sum())).astype(np.int32)
    return g

pop = [random_genome() for _ in range(POP)]
fit = [acc(g, Xfit, yfit) for g in pop]
t0 = time.time()
for gen in range(GENS):
    order = np.argsort(fit)[::-1]
    new = [pop[i] for i in order[:2]]
    while len(new) < POP:
        cand = rng.choice(POP, size=(2, 3), replace=True)
        p1 = pop[max(cand[0], key=lambda i: fit[i])]
        p2 = pop[max(cand[1], key=lambda i: fit[i])]
        new.append(mutate(crossover(p1, p2)))
    pop = new
    fit = [acc(g, Xfit, yfit) for g in pop]
best = pop[int(np.argmax([acc(g, Xval, yval) for g in pop]))]
val_acc = acc(best, Xval, yval); test_acc = acc(best, Xte, yte)
vec = forward(best, Xte)
mism = 0
for r in range(0, len(Xte), 20):
    hb = [int(v) for v in Xte[r]]
    for wires, tables in best:
        nxt = []
        for o in range(wires.shape[0]):
            v = 0
            for k in range(K): v |= hb[wires[o, k]] << k
            nxt.append(int(tables[o, v]))
        hb = nxt
    mism += int(hb != vec[r].tolist())
bytes_ = sum(t.size for _, t in best) // 8
out = dict(seed=SEED, task="digits", method="genetic", val_acc=round(val_acc, 4), test_acc=round(test_acc, 4),
           mismatches=mism, checked=len(range(0, len(Xte), 20)), table_bytes=int(bytes_), gens=GENS, pop=POP,
           seconds=round(time.time() - t0, 1))
print(json.dumps(out))
with open("/home/user/CORETEX/demo/genetic/results.jsonl", "a") as f: f.write(json.dumps(out) + "\n")
