
"""coretex_scope.py — does every coin/algorithm need its own LUT?

No. The LUT is a function of the cutpoint ladder, not of the coin. One 2 KiB table
serves every chain; each chain contributes a single scalar. This measures the
marginal cost of adding a coin, and ranks the corpus by actual attackability.
"""
import json, math, time
import torch

TIERS = 32
REACH = "/home/nitro/coins/attack_surface/reachable.json"
OUT   = "/home/nitro/coretex/results/scope.json"


def build_lut(cp):
    """LUT[z] packs 32 2-bit tier decisions. Depends only on cp, never on the coin."""
    lut = torch.zeros(256, dtype=torch.int64)
    for z in range(256):
        w = 0
        for m, c in enumerate(cp):
            if z >= c: w |= (1 << (2 * m))
        lut[z] = w
    return lut


def main():
    d = json.load(open(REACH))
    scored = d["scored"]
    print(f"coins with measured hashrate + live nethash: {len(scored)}")

    rigs = [c["rigs_for_33pct"] for c in scored if c.get("rigs_for_33pct")]
    lo, hi = math.log10(min(rigs)), math.log10(max(rigs))
    print(f"rigs-for-33%: min {min(rigs):.3f}  max {max(rigs):.1f}  (log span {hi-lo:.2f} decades)")

    # ONE global ladder over the log range. Shared by every coin and every algorithm.
    cp = [int(round(255 * (lo + i*(hi-lo)/(TIERS-1) - lo) / (hi-lo))) for i in range(TIERS)]

    # marginal cost of adding a coin: one u8 scalar, zero new kernels, zero new LUTs
    t0 = time.perf_counter()
    lut = build_lut(cp)
    t_build = time.perf_counter() - t0

    t0 = time.perf_counter()
    for _ in range(1000):
        build_lut(cp)
    t_rebuild = (time.perf_counter() - t0) / 1000

    def z_of(r):
        # INVERTED: fewer rigs to reach 33% == more attackable == higher tier.
        x = math.log10(max(r, 1e-6))
        return max(0, min(255, int(round(255 * (hi - x) / (hi - lo)))))

    print(f"\nLUT: {lut.numel()} entries x 8 B = {lut.numel()*8/1024:.1f} KiB   "
          f"build {t_build*1e6:.0f} us   rebuild {t_rebuild*1e6:.0f} us")
    print(f"per-coin marginal cost: 1 byte (the scalar). No new kernel, no new table.")
    print(f"if you DID build one LUT per coin: {len(scored)} x 2 KiB = {len(scored)*2:.0f} KiB wasted")

    rows = []
    for c in scored:
        r = c.get("rigs_for_33pct")
        if not r: continue
        z = z_of(r)
        v = int(lut[z])
        tiers_met = sum((v >> (2*m)) & 1 for m in range(TIERS))
        rows.append((c["coin"], c.get("algorithm",""), r, c.get("rigs_for_51pct"),
                     c.get("chain_daily_usd"), tiers_met, z))
    rows.sort(key=lambda x: x[2])

    print(f"\n{'coin':<8} {'algorithm':<16} {'rigs33%':>9} {'rigs51%':>9} {'chain$/day':>11} {'tiers':>6}")
    for r in rows:
        print(f"{r[0]:<8} {str(r[1])[:16]:<16} {r[2]:>9.1f} {str(round(r[3],1) if r[3] else '-'):>9} "
              f"{('%.2f'%r[4]) if r[4] is not None else '-':>11} {r[5]:>6}")

    json.dump({"ladder_log10_lo": lo, "ladder_log10_hi": hi, "cutpoints": cp,
               "lut_bytes": lut.numel()*8, "rebuild_us": t_rebuild*1e6,
               "coins": [{"coin": r[0], "algorithm": r[1], "rigs_33": r[2],
                          "rigs_51": r[3], "chain_usd_day": r[4], "tiers_met": r[5]}
                         for r in rows]}, open(OUT, "w"), indent=1)
    print(f"\nwrote {OUT}")


if __name__ == "__main__":
    main()
