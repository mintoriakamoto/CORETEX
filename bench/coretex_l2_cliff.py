
"""biject_swarm.py — family B scaling + the L2 cliff.

Question 1: does the gather cost scale linearly with table count?
Question 2: if it collapses, is it compute or working set?

Sweep N at fixed T. If speedup returns as N shrinks, the wall is L2, not the gather.
"""
import json, time, sys
import torch, triton
import triton.language as tl

DEV = "cuda"
TIERS = 32
L2_BYTES = 24 * 1024 * 1024


@triton.jit
def _k_swarm(Z, LUTS, O, n, T: tl.constexpr, BLOCK: tl.constexpr):
    pid = tl.program_id(0)
    b = pid * BLOCK + tl.arange(0, BLOCK)
    for t in tl.static_range(T):
        q = tl.load(Z + t * n + b, mask=b < n, other=0).to(tl.int64)
        v = tl.load(LUTS + t * 256 + q, mask=b < n, other=0)
        tl.store(O + t * n + b, v, mask=b < n)


@triton.jit
def _k_arith(Z, CUT, O, n, T: tl.constexpr, M: tl.constexpr, BLOCK: tl.constexpr):
    pid = tl.program_id(0)
    b = pid * BLOCK + tl.arange(0, BLOCK)
    for t in tl.static_range(T):
        z = tl.load(Z + t * n + b, mask=b < n, other=0).to(tl.int64)
        acc = tl.zeros((BLOCK,), dtype=tl.int64)
        for m in tl.static_range(M):
            c = tl.load(CUT + t * M + m).to(tl.int64)
            acc = acc | (tl.where(z >= c, 1, 0).to(tl.int64) << (2 * m))
        tl.store(O + t * n + b, acc, mask=b < n)


def tiers(m=TIERS, lo=0, hi=255):
    step = (hi - lo) / (m - 1)
    return [int(round(lo + i * step)) for i in range(m)]


def make_lut(cp):
    lut = torch.zeros(256, dtype=torch.int64)
    for z in range(256):
        w = 0
        for m, c in enumerate(cp):
            if z >= c: w |= (1 << (2 * m))
        lut[z] = w
    return lut


def bench(fn, iters=30, warmup=10):
    for _ in range(warmup): fn()
    torch.cuda.synchronize()
    t0 = time.perf_counter()
    for _ in range(iters): fn()
    torch.cuda.synchronize()
    return (time.perf_counter() - t0) / iters


def main():
    cp = tiers()
    lut1 = make_lut(cp)
    print(f"L2 on this card: {L2_BYTES/1048576:.0f} MiB")
    print(f"{'T':>3} {'N':>10} {'ws MiB':>8} {'lut us':>8} {'arith us':>9} {'speedup':>8}")
    for T in (1, 4):
        for N in (65536, 262144, 1048576, 2097152):
            ws = T * N * 9 / 1048576.0        # 1 B z + 8 B out per row per table
            Z = torch.randint(0, 255, (T, N), dtype=torch.uint8, device=DEV).contiguous()
            LUTS = torch.stack([lut1] * T).contiguous().to(DEV)
            CUT = torch.tensor(cp * T, dtype=torch.int64, device=DEV)
            O_l = torch.zeros(T * N, dtype=torch.int64, device=DEV)
            O_a = torch.zeros(T * N, dtype=torch.int64, device=DEV)
            BLOCK, W = 512, 8
            grid = (triton.cdiv(N, BLOCK),)
            f_l = lambda: _k_swarm[grid](Z, LUTS, O_l, N, T=T, BLOCK=BLOCK, num_warps=W)
            f_a = lambda: _k_arith[grid](Z, CUT, O_a, N, T=T, M=TIERS, BLOCK=BLOCK, num_warps=W)
            f_l(); f_a(); torch.cuda.synchronize()
            t_l, t_a = bench(f_l), bench(f_a)
            print(f"{T:>3} {N:>10,} {ws:>8.1f} {t_l*1e6:8.1f} {t_a*1e6:9.1f} {t_a/t_l:8.3f}")


if __name__ == "__main__":
    main()
