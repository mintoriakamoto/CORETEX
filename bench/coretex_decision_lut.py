
"""lut_coin_screen.py v3 — fair 32-lane comparison, realistic u8-in traffic.

Application: a chain's exposure index (u8) screened against 32 attackability tiers.
One u64 gather vs a 32-iteration compare/shift loop. Same input, same output.
"""
import json, time, sys
import torch, triton
import triton.language as tl

DEV = "cuda"
N_DEFAULT = 2_097_152
M = 32


@triton.jit
def _k_lut(Z, LUT, O, n, BLOCK: tl.constexpr):
    pid = tl.program_id(0)
    b = pid * BLOCK + tl.arange(0, BLOCK)
    q = tl.load(Z + b, mask=b < n, other=0).to(tl.int64)
    d = tl.load(LUT + q, mask=b < n, other=0)      # ONE u64 gather, L1-resident
    tl.store(O + b * 2,     (d & 0xFFFFFFFF).to(tl.uint32), mask=b < n)
    tl.store(O + b * 2 + 1, (d >> 32).to(tl.uint32),     mask=b < n)


@triton.jit
def _k_arith(Z, CUT, O, n, M: tl.constexpr, BLOCK: tl.constexpr):
    pid = tl.program_id(0)
    b = pid * BLOCK + tl.arange(0, BLOCK)
    z = tl.load(Z + b, mask=b < n, other=0).to(tl.int64)
    acc = tl.zeros((BLOCK,), dtype=tl.int64)
    for m in tl.static_range(M):
        c = tl.load(CUT + m).to(tl.int64)
        acc = acc | (tl.where(z >= c, 1, 0).to(tl.int64) << (2 * m))
    tl.store(O + b * 2,     (acc & 0xFFFFFFFF).to(tl.uint32), mask=b < n)
    tl.store(O + b * 2 + 1, (acc >> 32).to(tl.uint32),        mask=b < n)


def build_cutpoints(m=32, lo=0, hi=255):
    step = (hi - lo) / (m - 1)
    return [int(round(lo + i * step)) for i in range(m)]


def build_lut(cp):
    lut = torch.zeros(256, dtype=torch.int64)
    for z in range(256):
        w = 0
        for m, c in enumerate(cp):
            if z >= c: w |= (1 << (2 * m))
        lut[z] = w
    return lut


def bench(fn, iters=50, warmup=15):
    for _ in range(warmup): fn()
    torch.cuda.synchronize()
    t0 = time.perf_counter()
    for _ in range(iters): fn()
    torch.cuda.synchronize()
    return (time.perf_counter() - t0) / iters


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else N_DEFAULT
    cp = build_cutpoints(M)
    lut = build_lut(cp).to(DEV)
    cut = torch.tensor(cp, dtype=torch.int64, device=DEV)

    rows = json.load(open("/home/nitro/coins/attack_surface/assessment.json"))["rows"]
    scores = [r["eclipse_score"] for r in rows if r["eclipse_score"] is not None]
    z_real = torch.tensor([min(255, max(0, int(round(s*255.0/100.0)))) for s in scores],
                          dtype=torch.uint8, device=DEV)
    Z = z_real.repeat((n // z_real.numel()) + 1)[:n].contiguous()

    O_lut = torch.zeros(n*2, dtype=torch.int32, device=DEV)
    O_ar  = torch.zeros(n*2, dtype=torch.int32, device=DEV)
    BLOCK, W = 512, 8
    grid = (triton.cdiv(n, BLOCK),)

    f_lut = lambda: _k_lut[grid](Z, lut, O_lut, n, BLOCK=BLOCK, num_warps=W)
    f_ar  = lambda: _k_arith[grid](Z, cut, O_ar, n, M=M, BLOCK=BLOCK, num_warps=W)

    f_lut(); f_ar(); torch.cuda.synchronize()
    eq = torch.equal(O_lut, O_ar)

    t_lut, t_ar = bench(f_lut), bench(f_ar)
    r_lut, r_ar = n/t_lut, n/t_ar
    traffic = 1 + 8

    print(f"n={n:,}  M={M}  BLOCK={BLOCK}  warps={W}  {torch.cuda.get_device_name(0)}")
    print(f"u8 z in / 8 B packed out  ({traffic} B/row)")
    print(f"bit-exact equivalence: {eq}")
    print(f"  LUT gather  {t_lut*1e6:8.1f} us  {r_lut/1e9:7.2f}e9 rows/s  {r_lut*traffic/1e9:6.1f} GB/s")
    print(f"  arithmetic  {t_ar*1e6:8.1f} us  {r_ar/1e9:7.2f}e9 rows/s  {r_ar*traffic/1e9:6.1f} GB/s")
    print(f"  speedup     {t_ar/t_lut:7.3f}x   decisions/s {r_lut*M/1e9:.1f}e9")

    prof = O_lut[0::2].to(torch.int64) | (O_lut[1::2].to(torch.int64) << 32)
    prof = prof[:z_real.numel()]
    tiers = torch.stack([(prof >> (2*m)) & 1 for m in range(M)], 1).sum(1)
    idx = torch.argsort(tiers, descending=True)
    print("\ntop 5 exposed (tiers met of 32):")
    for i in idx[:5].tolist():
        print(f"  {rows[i]['package'][:40]:40s} score={scores[i]:5.1f} tiers={int(tiers[i]):2d}/32")


if __name__ == "__main__":
    main()
