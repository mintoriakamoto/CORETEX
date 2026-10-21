# Block-size sweep for the integer count kernel (Triton). Copyright (c) 2026 Jonathan Cook.
# Usage: python3 bench/block_sweep.py [n_million] ; prints one line per (BLOCK, num_warps).
# Correctness: approve-count must equal the numpy reference for the same input. A mismatch aborts.
import sys, time, numpy as np, torch, triton, triton.language as tl

@triton.jit
def _k_count(Z, OUT, n, BLOCK: tl.constexpr):
    pid = tl.program_id(0)
    b = pid * BLOCK + tl.arange(0, BLOCK)
    m = b < n
    z = tl.load(Z + b, mask=m, other=0).to(tl.int32)
    t = z & 127
    r = (z >> 7) & 127
    flag = (z >> 14) == 0
    ok = flag & (5 * t - 4 * r >= 143) & m
    tl.atomic_add(OUT, tl.sum(ok.to(tl.int64), axis=0))

def ref_count(z):
    t = z & 127; r = (z >> 7) & 127
    return int((((z >> 14) == 0) & (5 * t - 4 * r >= 143)).sum())

def main():
    n = int(float(sys.argv[1]) * 1e6) if len(sys.argv) > 1 else 200_000_000
    dev = "cuda"
    rng = np.random.default_rng(0)
    z_np = rng.integers(0, 65536, size=n, dtype=np.uint16).astype(np.int32)
    z = torch.from_numpy(z_np).to(dev)
    want = ref_count(z_np)
    print(f"device={torch.cuda.get_device_name(0)} n={n:,} reference_count={want}")
    for block in [256, 512, 1024, 2048, 4096, 8192, 16384]:
        for warps in [2, 4, 8]:
            out = torch.zeros(1, dtype=torch.int64, device=dev)
            grid = (triton.cdiv(n, block),)
            def run():
                out.zero_()
                _k_count[grid](z, out, n, BLOCK=block, num_warps=warps)
            run(); torch.cuda.synchronize()
            best = 1e9
            for _ in range(7):
                t0 = time.perf_counter(); run(); torch.cuda.synchronize()
                best = min(best, time.perf_counter() - t0)
            got = int(out.item())
            if got != want:
                sys.exit(f"MISMATCH BLOCK={block} warps={warps}: {got} != {want}")
            print(f"BLOCK={block:6d} warps={warps}  programs={grid[0]:>9,}  {n/best/1e9:8.2f}e9 dec/s  count OK")

if __name__ == "__main__":
    main()
