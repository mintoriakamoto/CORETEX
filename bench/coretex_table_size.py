#!/usr/bin/env python3
"""Is the TABLE size constrained, or only the INPUT working set?

Earlier sweeps varied the input working set and found the L2 cliff (3.77x inside
24 MiB, 1.0x outside). But the table was always 2 KiB, so we never learned whether
a big table is expensive. This sweeps TABLE size at a FIXED input size.

If throughput is flat, the table is free up to L2 and a per-coin table costs nothing.
"""
import torch, triton, triton.language as tl, time

@triton.jit
def gather_kernel(IDX, OUT, TBL, N: tl.constexpr, MASK: tl.constexpr, BLOCK: tl.constexpr):
    pid = tl.program_id(0)
    off = pid * BLOCK + tl.arange(0, BLOCK)
    m = off < N
    i = tl.load(IDX + off, mask=m, other=0)
    v = tl.load(TBL + (i & MASK))
    tl.store(OUT + off, v, mask=m)

def bench(table_bytes, n=2_097_152, block=512, warps=8, iters=30):
    T = torch.randint(0, 256, (table_bytes,), device="cuda", dtype=torch.uint8)
    idx = torch.randint(0, table_bytes, (n,), device="cuda", dtype=torch.int32)
    out = torch.empty(n, device="cuda", dtype=torch.uint8)
    mask = table_bytes - 1
    assert table_bytes & mask == 0, "table must be a power of two"
    grid = (triton.cdiv(n, block),)
    for _ in range(5):
        gather_kernel[grid](idx, out, T, n, mask, block, num_warps=warps)
    torch.cuda.synchronize()
    t0 = time.perf_counter()
    for _ in range(iters):
        gather_kernel[grid](idx, out, T, n, mask, block, num_warps=warps)
    torch.cuda.synchronize()
    dt = (time.perf_counter() - t0) / iters
    return n / dt / 1e9, n * 5 / dt / 1e9   # Grows/s, GB/s (4B idx + 1B out)

print(f"input working set FIXED: N=2,097,152 (8 MiB idx + 2 MiB out)")
print(f"{'table':>10} {'rows/s':>12} {'GB/s':>8}")
prev = None
for tb in (256, 4096, 65536, 262144, 1048576, 4194304):
    rows, gbs = bench(tb)
    delta = "" if prev is None else f"  ({(rows/prev-1)*100:+.1f}%)"
    print(f"{tb:>10,} {rows*1e9:>12.2f}e9 {gbs:>8.1f}{delta}")
    prev = rows
