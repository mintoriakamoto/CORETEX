
"""unary_lut_bench.py — where does a transcendental LUT pay for itself?

int8 in -> int8 out, chained sigmoids (elementwise chains are what real nets do).
expf math vs a 256-entry table gather. Table is kept in index space (0..255) so
a chain of gathers is valid by construction.
"""
import time, math, sys
import torch, triton
import triton.language as tl

DEV = "cuda"
N = int(sys.argv[1]) if len(sys.argv) > 1 else 2_097_152
S = 16.0          # int8 index -> logit scale


@triton.jit
def _k_expf(X, O, n, CHAIN: tl.constexpr, S: tl.constexpr, BLOCK: tl.constexpr):
    pid = tl.program_id(0)
    b = pid * BLOCK + tl.arange(0, BLOCK)
    x = tl.load(X + b, mask=b < n, other=0).to(tl.float32) / S
    for _ in tl.static_range(CHAIN):
        x = 1.0 / (1.0 + tl.exp(-x)) * 8.0 - 4.0
        q = tl.minimum(tl.maximum(tl.floor(x * S + 128.5), 0.0), 255.0)  # requantize
        x = (q - 128.0) / S
    tl.store(O + b, (x * S).to(tl.int8), mask=b < n)


@triton.jit
def _k_lut(X, LUT, O, n, CHAIN: tl.constexpr, BLOCK: tl.constexpr):
    pid = tl.program_id(0)
    b = pid * BLOCK + tl.arange(0, BLOCK)
    q = tl.load(X + b, mask=b < n, other=0).to(tl.int64) + 128
    for _ in tl.static_range(CHAIN):
        q = tl.load(LUT + q, mask=b < n, other=0)      # one 256-entry gather
    tl.store(O + b, (q - 128).to(tl.int8), mask=b < n)


def bench(fn, iters=50, warmup=15):
    for _ in range(warmup): fn()
    torch.cuda.synchronize()
    t0 = time.perf_counter()
    for _ in range(iters): fn()
    torch.cuda.synchronize()
    return (time.perf_counter() - t0) / iters


def main():
    def enc(v):
        return max(0, min(255, round(v * S) + 128))
    lut = torch.tensor(
        [enc((1.0/(1.0+math.exp(-((i-128)/S))))*8.0 - 4.0) for i in range(256)],
        dtype=torch.int64, device=DEV)

    X = torch.randint(-128, 127, (N,), dtype=torch.int8, device=DEV)
    print(f"n={N:,}  int8 in/out  {torch.cuda.get_device_name(0)}")
    print(f"{'chain':>5} {'expf us':>9} {'lut us':>8} {'expf e9/s':>10} {'lut e9/s':>9} {'speedup':>8} {'match%':>7}")
    for chain in (1, 2, 4, 8):
        Oe = torch.zeros(N, dtype=torch.int8, device=DEV)
        Ol = torch.zeros(N, dtype=torch.int8, device=DEV)
        BLOCK, W = 1024, 8
        grid = (triton.cdiv(N, BLOCK),)
        f_e = lambda: _k_expf[grid](X, Oe, N, CHAIN=chain, S=S, BLOCK=BLOCK, num_warps=W)
        f_l = lambda: _k_lut[grid](X, lut, Ol, N, CHAIN=chain, BLOCK=BLOCK, num_warps=W)
        f_e(); f_l(); torch.cuda.synchronize()
        m = (Oe == Ol).float().mean().item() * 100
        t_e, t_l = bench(f_e), bench(f_l)
        print(f"{chain:>5} {t_e*1e6:9.1f} {t_l*1e6:8.1f} {N/t_e/1e9:10.2f} {N/t_l/1e9:9.2f} {t_e/t_l:8.3f} {m:7.2f}")


if __name__ == "__main__":
    main()
