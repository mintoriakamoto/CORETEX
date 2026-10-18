#!/usr/bin/env python3
"""Does the table-size cost survive when the kernel does real work?

Sweeps the verdict-table size of the actual 32-threshold decision kernel.
If the LUT/arithmetic ratio holds flat, table size is hidden by the work.
If it decays, keep tables small.
"""
import torch, triton, triton.language as tl, time

@triton.jit
def lut_kernel(IDX, TBL, OUT, N: tl.constexpr, MASK: tl.constexpr, BLOCK: tl.constexpr):
    pid = tl.program_id(0)
    off = pid * BLOCK + tl.arange(0, BLOCK)
    m = off < N
    i = tl.load(IDX + off, mask=m, other=0)
    tl.store(OUT + off, tl.load(TBL + (i & MASK)), mask=m)

@triton.jit
def arith_kernel(IDX, THR, OUT, N: tl.constexpr, BLOCK: tl.constexpr):
    pid = tl.program_id(0)
    off = pid * BLOCK + tl.arange(0, BLOCK)
    m = off < N
    x = tl.load(IDX + off, mask=m, other=0)
    acc = tl.zeros((BLOCK,), dtype=tl.int64)
    for k in tl.static_range(32):
        t = tl.load(THR + k)
        acc = acc | ((x > t).to(tl.int64) << k)
    tl.store(OUT + off, acc, mask=m)

def run(fn, *args, iters=25, **kw):
    for _ in range(5): fn(*args, **kw)
    torch.cuda.synchronize()
    t0 = time.perf_counter()
    for _ in range(iters): fn(*args, **kw)
    torch.cuda.synchronize()
    return (time.perf_counter() - t0) / iters

n, block = 2_097_152, 512
idx = torch.randint(0, 2**31 - 1, (n,), device="cuda", dtype=torch.int64)
idx8 = (idx & 0xFFFF).to(torch.uint16)   # 4 MiB in + 16 MiB out = 20 MiB, the fast regime
thr = torch.tensor([2**31 // 33 * (k + 1) for k in range(32)], device="cuda", dtype=torch.int64)
out = torch.empty(n, device="cuda", dtype=torch.int64)
grid = (triton.cdiv(n, block),)

t_arith = run(arith_kernel[grid], idx8, thr, out, n, block, num_warps=8)
a_rows = n / t_arith
print(f"arithmetic baseline (32 compares): {a_rows/1e9:.2f}e9 rows/s\n")
print(f"{'verdict table':>14} {'bytes':>9} {'LUT rows/s':>12} {'speedup':>8}")
for entries in (256, 1024, 8192, 32768, 65536):
    tbl = torch.randint(0, 2**40, (entries,), device="cuda", dtype=torch.int64)
    mask = entries - 1
    t = run(lut_kernel[grid], idx8, tbl, out, n, mask, block, num_warps=8)
    r = n / t
    print(f"{entries:>14,} {entries*8:>9,} {r/1e9:>12.2f}e9 {r/a_rows:>7.2f}x")
