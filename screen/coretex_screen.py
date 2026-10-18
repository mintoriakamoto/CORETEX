
"""biject_screen.py — exploit-all, with axis DIRECTIONS fixed.

v1 ranked LTC #1 because 6 of 10 axes were coverage/maturity features.
More seeds and older age are SAFETY signals, not risk signals.
This version inverts them and reports both rankings so the difference is visible.
"""
import json, csv
import torch

TIERS = 32
SRC = "/home/nitro/coins/attack_surface/assessment.json"
MC  = "/home/nitro/coins/attack_surface/magic_collisions.json"
OUT = "/home/nitro/coretex/screen/corpus_verdicts.csv"


def tiers(m=TIERS, lo=0, hi=255):
    step = (hi - lo) / (m - 1)
    return [int(round(lo + i * step)) for i in range(m)]


def build_lut(cp):
    return torch.tensor([sum((1 << (2*m)) for m, c in enumerate(cp) if z >= c)
                         for z in range(256)], dtype=torch.int64)


def load():
    rows = json.load(open(SRC))["rows"]
    mc = json.load(open(MC))
    shared = {}
    if isinstance(mc, dict):
        for k, v in mc.items():
            if isinstance(v, list): shared[str(k).lower()] = len(v)
            elif isinstance(v, dict) and "chains" in v: shared[str(k).lower()] = len(v["chains"])
    return rows, shared


def q(v, hi):
    if v is None: return 0
    return max(0, min(255, int(round(255.0 * min(v, hi) / hi))))


def build_planes(rows, shared, invert_maturity):
    # (name, extractor) -- direction documented per axis
    axes = [
        ("eclipse",     lambda r: q(r.get("eclipse_score"), 100)),          # up = riskier
        ("seed_inv",    lambda r: 255 - q(r.get("seed_count"), 12)),        # fewer seeds = riskier
        ("age_inv",     lambda r: 255 - q(r.get("age_days"), 3650)),        # younger = riskier
        ("binaries",    lambda r: q(r.get("binaries_scanned"), 40)),        # coverage
        ("evidence",    lambda r: q(len(r.get("evidence") or []), 20)),     # coverage
        ("magic",       lambda r: 255 if r.get("magic_hex") else 0),        # we can speak to it
        ("port",        lambda r: 255 if r.get("p2p_port") else 0),         # reachable
        ("source",      lambda r: 255 if r.get("source_found") else 0),     # code readable
        ("live",        lambda r: 255 if (lambda lv: lv.get("ok") if isinstance(lv, dict) else bool(lv))(r.get("live")) else 0),
        ("magic_shared",lambda r: q(shared.get(str(r.get("magic_hex") or "").lower(), 0), 20)),  # collision = riskier
    ]
    if not invert_maturity:
        def _flip(f):
            return lambda r: 255 - f(r)
        axes = [(n, _flip(f) if n.endswith("_inv") else f) for n, f in axes]
    names = [n for n, _ in axes]
    Z = torch.tensor([[f(r) for r in rows] for _, f in axes], dtype=torch.uint8)
    return names, Z


def rank(names, Z, rows, lut):
    V = lut[Z.to(torch.int64)]
    bits = torch.stack([(V >> (2*m)) & 1 for m in range(TIERS)], 0).sum(0)
    total = bits.sum(0)
    return torch.argsort(total, descending=True), total, bits


def main():
    rows, shared = load()
    lut = build_lut(tiers())

    for label, inv in (("v1  naive directions (coverage score)", False),
                       ("v2  maturity axes inverted (risk score)", True)):
        names, Z = build_planes(rows, shared, inv)
        order, total, bits = rank(names, Z, rows, lut)
        print(f"\n=== {label} ===")
        print(f"axes: {', '.join(names)}   verdict width: {len(names)*TIERS} bits")
        print(f"{'rank':>4} {'package':<30} {'bits':>5} {'magic':>10} {'age_d':>7} {'seeds':>6} {'ecl':>5}")
        for rk, i in enumerate(order.tolist()[:8], 1):
            r = rows[i]
            print(f"{rk:>4} {r['package'][:30]:<30} {int(total[i]):>5} "
                  f"{str(r.get('magic_hex')):>10} {str(r.get('age_days')):>7} "
                  f"{str(r.get('seed_count')):>6} {str(r.get('eclipse_score')):>5}")

        if inv:
            with open(OUT, "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["rank","package","risk_bits_of_320","eclipse_score","magic_hex",
                            "p2p_port","age_days","seed_count","live"] + [f"a_{n}" for n in names])
                for rk, i in enumerate(order.tolist(), 1):
                    r = rows[i]
                    lv = r.get("live"); lvok = lv.get("ok") if isinstance(lv, dict) else lv
                    w.writerow([rk, r["package"], int(total[i]), r.get("eclipse_score"),
                                r.get("magic_hex"), r.get("p2p_port"), r.get("age_days"),
                                r.get("seed_count"), lvok] + [int(bits[t][i]) for t in range(len(names))])
            print(f"\nwrote {OUT}")

    # agreement between the two rankings
    n1, Z1 = build_planes(rows, shared, False); o1, t1, _ = rank(n1, Z1, rows, lut)
    n2, Z2 = build_planes(rows, shared, True);  o2, t2, _ = rank(n2, Z2, rows, lut)
    top100_a, top100_b = set(o1.tolist()[:100]), set(o2.tolist()[:100])
    print(f"\ntop-100 overlap between naive and risk ranking: {len(top100_a & top100_b)}/100")
    print(f"spearman-ish: mean rank shift {float((torch.argsort(o1).float() - torch.argsort(o2).float()).abs().mean()):.0f} places")


if __name__ == "__main__":
    main()
