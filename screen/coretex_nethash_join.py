
"""coretex_nethash_join.py — close the second gate.

WhatToMine keys coins by full name; the ticker is in `tag`. A chain can appear
more than once (Tari runs Cuckaroo29 and SHA3x), so every matching entry is scored.
"""
import json

WTM = "/tmp/wtm.json"
LEDGER = "/home/nitro/coins/attack_surface/measured_hashrates.json"
REACH = "/home/nitro/coins/attack_surface/reachable.json"
OUT = "/home/nitro/coretex/results/nethash_join.json"

ALGO_MAP = {
    "KarlsenHashV2": "Karlsenhashv2", "Etchash": "Etchash", "FishHash": "FishHash",
    "NexaPow": "NexaPow", "BeamHashIII": "BeamHashIII", "Ethash": "Ethash",
    "Sha3x-Tari": "Sha3x", "SHA3x": "Sha3x", "Cuckaroo29": "Cuckaroo29",
    "Autolykos": "Autolykos", "Octopus": "Octopus", "ZelHash": "ZelHash",
    "HeavyHash-Pyrin": "HeavyHash-Pyrin", "SHA256-GRAM": "SHA256-GRAM",
    "Blake3-Alephium": "Aleph", "Sha512/256D": "Radiant",
    "EthashB3": "EthashB3", "Ubqhash": "Ubqhash", "Cuckatoo32": "Cuckatoo32",
    "KawPow": None, "ProgPow": None, "ProgPowZ": None, "EvrProgPow": None,
    "FiroPow": None, "Qhash": None, "QPoW": None, "MeowPow": None,
    "Blake3DCR": None, "Xelishashv3": None, "CryptoNightGPU": None,
    "DynexSolve": None, "Verthash": None, "Abelhash": None, "Pearl": None,
    "CuckooCycle": None,
}


def main():
    wtm = json.load(open(WTM))["coins"]
    led = json.load(open(LEDGER))["algos"]
    reach = json.load(open(REACH))
    before = {c["coin"] for c in reach["scored"]}
    unmeasured = [u for u in (reach.get("unmeasured") or []) if isinstance(u, dict)]

    by_tag = {}
    for k, v in wtm.items():
        t = (v.get("tag") or "").upper()
        if t:
            by_tag.setdefault(t, []).append((k, v))

    rows, blocked = [], []
    for u in unmeasured:
        t = (u.get("coin") or "").upper()
        hits = by_tag.get(t)
        if not hits:
            blocked.append({"coin": t, "algorithm": u.get("algorithm"), "why": "not on WhatToMine"})
            continue
        for name, v in hits:
            algo = v.get("algorithm")
            if algo not in ALGO_MAP:
                blocked.append({"coin": t, "algorithm": algo, "why": f"unmapped algo {algo}"})
                continue
            key = ALGO_MAP[algo]
            if key is None:
                blocked.append({"coin": t, "algorithm": algo, "why": "no miner for this algo"})
                continue
            ent = led.get(key) or {}
            hs, unit = ent.get("hs"), ent.get("unit")
            if not hs or unit != "H/s":
                blocked.append({"coin": t, "algorithm": algo,
                                "why": f"measured {hs} {unit}" if hs else "hashrate not measured"})
                continue
            net = v.get("nethash")
            if not net:
                blocked.append({"coin": t, "algorithm": algo, "why": "no nethash"})
                continue
            rows.append({
                "coin": t, "name": name, "algorithm": algo,
                "nethash_hs": net, "measured_hs": hs,
                "rigs_33": net / 3.0 / hs, "rigs_51": net * 0.51 / hs,
                "chain_btc_day": v.get("btc_revenue"), "block_time": v.get("block_time"),
                "new": t not in before,
            })

    rows.sort(key=lambda r: r["rigs_33"])
    print(f"unmeasured examined: {len(unmeasured)}   scorable now: {len(rows)}   blocked: {len(blocked)}\n")
    print(f"{'coin':<8} {'algorithm':<13} {'nethash':>12} {'ours':>11} {'rigs33':>10} {'rigs51':>10} {'btc/day':>10}")
    for r in rows:
        print(f"{r['coin']:<8} {str(r['algorithm'])[:13]:<13} {r['nethash_hs']:>12.3e} "
              f"{r['measured_hs']:>11.3e} {r['rigs_33']:>10.2f} {r['rigs_51']:>10.1f} "
              f"{str(r.get('chain_btc_day')):>10}")

    print(f"\nblocked ({len(blocked)}) grouped by algo:")
    agg = {}
    for b in blocked:
        agg.setdefault(b["algorithm"], []).append(b["coin"])
    for a, cs in sorted(agg.items(), key=lambda x: -len(x[1])):
        print(f"  {str(a):<15} {len(cs)}  {', '.join(sorted(set(cs)))}")

    json.dump({"scored": rows, "blocked": blocked}, open(OUT, "w"), indent=1)
    print(f"\nwrote {OUT}")


if __name__ == "__main__":
    main()
