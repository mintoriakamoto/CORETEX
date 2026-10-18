"""Sample-efficiency wall. FIXED: one ground-truth boundary shared by train and test."""
import numpy as np
rng = np.random.default_rng(11)
d = 3
W_TRUE = rng.normal(0,1,d)          # drawn ONCE, shared by all splits
def make_data(n):
    X = rng.normal(0,1,(n,d))
    q = (X**2).sum(1) - d*0.9
    logit = 1.6*(X@W_TRUE)/np.sqrt(d) + 1.1*q
    y = (rng.random(n) < 1/(1+np.exp(-logit))).astype(np.int8)
    return X,y
def fit_lr(X,y,iters=400,lr=0.5):
    n,_=X.shape; W=np.zeros(d); b=0.0
    for _ in range(iters):
        p=1/(1+np.exp(-(X@W+b))); g=p-y
        W-=lr*(X.T@g)/n; b-=lr*g.mean()
    return W,b
BITS=6; CELLS=1<<(BITS*d); levels=1<<BITS
print(f"table = {CELLS} cells = {CELLS*2/8:.0f} B at 2-bit   (d={d}, {BITS} bits/feature)\n")
print(f"{'train n':>10} {'samp/cell':>10} {'LR acc':>8} {'LUT acc':>8} {'delta':>8}")
print("-"*52)
Xte,yte = make_data(400000)
for ntr in [10_000, 30_000, 100_000, 300_000, 1_000_000, 3_000_000]:
    Xtr,ytr = make_data(ntr)
    W,b = fit_lr(Xtr,ytr)
    base = ((Xte@W+b>0).astype(np.int8)==yte).mean()
    edges=[np.quantile(Xtr[:,j], np.linspace(0,1,levels+1)[1:-1]) for j in range(d)]
    def idx(A):
        I=np.zeros(len(A),dtype=np.int64)
        for j in range(d): I=(I<<BITS)|np.searchsorted(edges[j],A[:,j])
        return I
    Itr=idx(Xtr)
    cnt=np.bincount(Itr,minlength=CELLS); pos=np.bincount(Itr,weights=ytr,minlength=CELLS)
    prior=ytr.mean()
    lut=((pos+10*prior)/(cnt+10)>0.5).astype(np.int8)
    lut_acc=(lut[idx(Xte)]==yte).mean()
    print(f"{ntr:>10} {ntr/CELLS:>10.2f} {base:>8.3f} {lut_acc:>8.3f} {lut_acc-base:>+8.3f}")
