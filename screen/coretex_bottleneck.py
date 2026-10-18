#!/usr/bin/env python3
"""coretex-bottleneck - reverse-engineered bottleneck class for every coin.

    python3 screen/coretex_bottleneck.py --vram 6
    python3 screen/coretex_bottleneck.py --vram 6 --json > results/bottleneck_6gb.json
"""
import argparse, json, pathlib, sys
from collections import Counter

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from lib.coinmodel import build_row  # noqa: E402

WTM = "/tmp/wtm.json"
LEDGER = "/home/nitro/coins/attack_surface/measured_hashrates.json"

# WhatToMine algorithm name -> ledger key (case-insensitive)
ALGO_TO_LEDGER = {
    "karlsenhashv2": "Karlsenhashv2", "karlsen": "Karlsenhashv2",
    "etchash": "Etchash", "fishhash": "FishHash", "nexapow": "NexaPow",
    "beamhashiii": "BeamHashIII", "ethash": "Ethash", "sha3x": "Sha3x",
    "sha3x-tari": "Sha3x", "cuckaroo29": "Cuckaroo29", "autolykos": "Autolykos",
    "octopus": "Octopus", "zelhash": "ZelHash", "heavyhash-pyrin": "HeavyHash-Pyrin",
    "sha256-gram": "SHA256-GRAM", "blake3-alephium": "Aleph",
    "sha512/256d": "Radiant", "ethashb3": "EthashB3", "ubqhash": "Ubqhash",
    "cuckatoo32": "Cuckatoo32", "kawpow": "KawPow",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vram", type=float, default=6.0)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--wtm", default=WTM)
    ap.add_argument("--ledger", default=LEDGER)
    a = ap.parse_args()

    if not pathlib.Path(a.wtm).exists():
        sys.exit(f"missing {a.wtm} - re-fetch https://whattomine.com/coins.json first")

    wtm = json.load(open(a.wtm))["coins"]
    led = json.load(open(a.ledger))["algos"]

    rows = []
    for name, v in wtm.items():
        tag = (v.get("tag") or "").upper()
        if not tag or tag.startswith("NICEHASH"):
            continue
        key = ALGO_TO_LEDGER.get((v.get("algorithm") or "").lower())
        ent = led.get(key) or {}
        hs = ent.get("hs") if ent.get("unit") == "H/s" else None
        rows.append(build_row(v, hs, a.vram))

    order = {"memory_bound": 0, "compute_bound": 1, "dataset_bound": 2,
             "graph_search": 3, "unmeasured": 4, "dag_blocked": 5}
    rows.sort(key=lambda r: (order.get(r["class"], 9), r["rigs_33"] or 0))

    if a.json:
        print(json.dumps(rows, indent=1))
        return

    print(f"VRAM {a.vram:g} GB - {len(rows)} coins\n")
    print(f"{'coin':<8} {'family':<12} {'class':<15} {'epoch':>6} {'DAG':>7} {'rigs33':>9}")
    for r in rows:
        dg = f"{r['dag_gib']:.2f}" if r["dag_gib"] else "-"
        print(f"{r['coin']:<8} {r['family']:<12} {r['class']:<15} "
              f"{str(r['epoch'] or '-'):>6} {dg:>7} {str(r['rigs_33'] or '-'):>9}")

    print("\nby class:", dict(Counter(r["class"] for r in rows)))
    print(f"LUT warranted for any coin: {any(r['lut_warranted'] for r in rows)}")


if __name__ == "__main__":
    main()
