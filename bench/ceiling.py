#!/usr/bin/env python3
"""ceiling.py — the maximum speedup any system can achieve, from its boundary list.

Every optimisation measured in this repo is the elimination of a boundary. The boundaries are
finite and each has a measured price. Therefore the maximum gain available to any system is the
product of the prices of the boundaries it crosses and could stop crossing.

That makes a falsification oracle: given a claim and the boundaries the claimed system crosses,
say whether the claim is physically possible on the hardware described — before running anything.

Usage:
    python3 ceiling.py --list
    python3 ceiling.py --system http,gpu,drift
    python3 ceiling.py --check 15500000 --system http

Prices are the ACHIEVABLE ratio (what you get by eliminating the boundary properly), not the
pure-latency ratio. Pure latency flatters; achievable does not.
"""

import argparse, math, sys

# (name, achievable gain if eliminated, source, note)
BOUNDARIES = {
    "http":      (923.0, "bench/ipc_ladder.c S4/S0",  "HTTP/1.1 + JSON over TCP loopback, keep-alive"),
    "tcp":       (750.0, "bench/ipc_ladder.c S3/S0",  "TCP loopback, binary framing"),
    "unix":      (348.0, "bench/ipc_ladder.c S2/S0",  "AF_UNIX SOCK_STREAM"),
    "syscall":   (27.9,  "bench/ipc_ladder.c S2/S1",  "one syscall pair, isolated"),
    "shm":       (12.5,  "bench/ipc_ladder.c S1/S0",  "cross-core cache line, no syscall"),
    "gpu":       (49.2,  "bench/zerocopy_cliff.cu A", "cudaMemcpy round trip, default design"),
    "gpu_best":  (8.8,   "bench/zerocopy_cliff.cu C", "persistent kernel + mapped flag"),
    "reg":       (14.98, "notes/PREDICTIVE_LAW.md",   "GPU local memory -> register"),
    "l1table":   (6.05,  "notes/PREDICTIVE_LAW.md",   "GPU table L2 -> L1, 256 KiB -> 2 KiB"),
    "l2input":   (3.79,  "notes/L2_CLIFF.md",         "GPU input working set DRAM -> L2, 36 -> 18 MiB"),
    "cpudram":   (7.75,  "bench/cpu_cliff_ab.c",      "CPU DRAM -> L1, saturated ILP (not the 90x latency figure)"),
    "fusion":    (5.7,   "notes/THIRD_CLIFF.md",      "kernel boundary elimination across L2"),
}

# known hardware ceilings, for checking claims about throughput rather than speedup
CEILINGS = {
    "gpu_dram_gbs":  (192.0,  "RTX 4050 GDDR6, ~192 GB/s (80% measured at 153)"),
    "gpu_l2_gbs":    (4460.0, "4.46e12 B/s L2 ceiling, notes/AUDIT3.md"),
    "gpu_smem_gbs":  (2090.0, "measured 2.09 TB/s conflict-free, notes/SMEM_VS_L1.md"),
    "cpu_dram_gbs":  (27.6,   "i5-13420H streaming, bench/hetero_split.cu"),
}


def system_ceiling(parts, verbose=True):
    total = 1.0
    rows = []
    for p in parts:
        if p not in BOUNDARIES:
            raise SystemExit(f"unknown boundary {p!r}; --list to see them")
        g, src, note = BOUNDARIES[p]
        total *= g
        rows.append((p, g, src, note))
    if verbose:
        print(f"{'boundary':10s} {'gain':>10s}  {'cumulative':>12s}  source")
        c = 1.0
        for p, g, src, note in rows:
            c *= g
            print(f"{p:10s} {g:9.2f}x  {c:11.1f}x  {src}")
        print(f"{'TOTAL':10s} {'':>10s}  {total:11.1f}x")
        print()
    return total


def check_claim(claim, parts):
    ceiling = system_ceiling(parts, verbose=False)
    print(f"claim          : {claim:,.0f}x")
    print(f"boundaries     : {', '.join(parts)}")
    print(f"ceiling        : {ceiling:,.1f}x")
    if claim <= ceiling:
        print(f"verdict        : POSSIBLE  (uses {100*claim/ceiling:.1f}% of the ceiling)")
    else:
        print(f"verdict        : IMPOSSIBLE  ({(claim/ceiling):,.0f}x above the ceiling)")
        # what would it take
        need = claim
        print(f"\nto be possible you would need to also eliminate:")
        for name, (g, src, note) in sorted(BOUNDARIES.items(), key=lambda kv: -kv[1][0]):
            if name in parts:
                continue
            need /= g
            print(f"  {name:10s} {g:9.2f}x  -> remaining claim {need:,.0f}x")
            if need <= 1:
                print(f"  ...that would do it, but only if the system crosses it")
                break
        if need > 1:
            print(f"  ...no combination of known boundaries closes a {need:,.0f}x gap")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--system", default="")
    ap.add_argument("--check", type=float, default=None)
    ap.add_argument("--ceilings", action="store_true")
    ap.add_argument("--throughput", type=float, default=None,
                    help="claimed ops/sec")
    ap.add_argument("--bytes-per", type=float, default=None,
                    help="bytes moved per op")
    ap.add_argument("--level", default="gpu_l2_gbs", choices=list(CEILINGS))
    a = ap.parse_args()

    if a.list or (not a.system and a.check is None and a.throughput is None):
        print("measured boundaries (achievable gain if eliminated):\n")
        for k, (g, src, note) in sorted(BOUNDARIES.items(), key=lambda kv: -kv[1][0]):
            print(f"  {k:10s} {g:9.2f}x   {note}\n{'':14s}src: {src}")
        print("\nNOTE: every price above is measured on ONE machine (RTX 4050 + i5-13420H).")
        print("The method transfers; the table does not. Re-measure before using it elsewhere.")
        print("\nhardware throughput ceilings:")
        for k, (v, note) in CEILINGS.items():
            print(f"  {k:14s} {v:10.1f}   {note}")
        return

    if a.ceilings:
        for k, (v, note) in CEILINGS.items():
            print(f"{k:14s} {v:10.1f}   {note}")
        return

    if a.throughput is not None:
        if a.bytes_per is None:
            raise SystemExit("--throughput needs --bytes-per")
        need = a.throughput * a.bytes_per          # bytes/s
        cap_gbs, note = CEILINGS[a.level]
        cap = cap_gbs * 1e9                        # bytes/s
        print(f"claim          : {a.throughput:,.3e} ops/s at {a.bytes_per} B/op")
        print(f"implied traffic: {need/1e9:,.1f} GB/s")
        print(f"{a.level:14s}  : {cap_gbs:,.1f} GB/s   ({note})")
        if need <= cap:
            print(f"verdict        : POSSIBLE  ({100*need/cap:.1f}% of the ceiling)")
        else:
            print(f"verdict        : IMPOSSIBLE  ({need/cap:.2f}x the ceiling)")
            print(f"                 max honest rate at {a.bytes_per} B/op = {cap/a.bytes_per:,.3e} ops/s")
        return

    parts = [p.strip() for p in a.system.split(",") if p.strip()]
    if a.check is not None:
        if not parts:
            raise SystemExit("--check needs --system")
        check_claim(a.check, parts)
    else:
        system_ceiling(parts)


if __name__ == "__main__":
    main()
