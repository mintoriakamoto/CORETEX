#!/usr/bin/env python3
"""coretex-feasibility — what can THIS gpu actually mine, and what would 33% cost.

Every mining calculator answers "is this coin profitable", assuming the algorithm
runs. None answer "can this card run the algorithm at all". Ethash-family epoch
DAGs grow without bound (1 GiB + epoch x 8 MiB), so a 6 GB card silently cannot
mine ETHW (27.3 GiB) or ETC (27.6 GiB) no matter what hashrate you quote.

    coretex-feasibility --vram 6
    coretex-feasibility --vram 6 8 12 24 --json
"""
import argparse, json, sys

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
from lib.coinmodel import (  # noqa: E402
    dag_bytes, epoch_for, usable_bytes, algo_family, FAMILY_DAG,
)

WTM = "/tmp/wtm.json"
LED = "/home/nitro/coins/attack_surface/measured_hashrates.json"

MAP_RAW = {"KarlsenHashV2":"Karlsenhashv2","Karlsen":"Karlsenhashv2","Etchash":"Etchash",
       "FishHash":"FishHash","NexaPow":"NexaPow","BeamHashIII":"BeamHashIII",
       "Ethash":"Ethash","Sha3x-Tari":"Sha3x","SHA3x":"Sha3x","Cuckaroo29":"Cuckaroo29",
       "Autolykos":"Autolykos","Octopus":"Octopus","ZelHash":"ZelHash",
       "HeavyHash-Pyrin":"HeavyHash-Pyrin","SHA256-GRAM":"SHA256-GRAM",
       "Blake3-Alephium":"Aleph","Sha512/256D":"Radiant","EthashB3":"EthashB3",
       "Ubqhash":"Ubqhash","Cuckatoo32":"Cuckatoo32","KawPow":"KawPow"}
MAP = {k.lower(): v for k, v in MAP_RAW.items()}   # WhatToMine casing varies
def analyse(vram_gb, wtm, led):
    usable = usable_bytes(vram_gb)
    minable, blocked_dag, blocked_algo = [], [], set()
    for name, v in wtm.items():
        tag = (v.get("tag") or "").upper()
        algo = v.get("algorithm")
        if not tag or not v.get("nethash") or tag.startswith("NICEHASH"):
            continue
        key = MAP.get((algo or "").lower())
        ent = led.get(key) or {}
        hs, unit = ent.get("hs"), ent.get("unit")
        epoch = dag = None
        fits = True
        if algo_family(algo) == FAMILY_DAG and v.get("last_block"):
            epoch = epoch_for(v["last_block"])
            dag = dag_bytes(epoch)
            fits = dag < usable
        if not fits:
            blocked_dag.append({"coin": tag, "algo": algo, "epoch": epoch,
                                "dag_gib": round(dag / 2**30, 2)})
        elif not hs or unit != "H/s":
            blocked_algo.add(algo)
        else:
            minable.append({"coin": tag, "algo": algo, "epoch": epoch,
                            "dag_gib": (round(dag/2**30, 2) if dag else None),
                            "nethash_hs": v["nethash"], "measured_hs": hs,
                            "rigs_33": round(v["nethash"]/3.0/hs, 1),
                            "rigs_51": round(v["nethash"]*0.51/hs, 1),
                            "chain_btc_day": v.get("btc_revenue")})
    minable.sort(key=lambda r: r["rigs_33"])
    blocked_dag.sort(key=lambda r: -r["dag_gib"])
    return {"vram_gb": vram_gb, "usable_gib": round(usable/2**30, 2),
            "minable": minable, "blocked_dag": blocked_dag,
            "blocked_unmeasured_algo": sorted(a for a in blocked_algo if a)}


def render(res):
    L = [f"VRAM {res['vram_gb']:g} GB -> {res['usable_gib']:.2f} GiB usable for a DAG", ""]
    if res["minable"]:
        L.append(f"{'coin':<8} {'algo':<14} {'epoch':>6} {'DAG GiB':>8} {'rigs33':>10} {'rigs51':>10}")
        for r in res["minable"]:
            dg = f"{r['dag_gib']:.2f}" if r["dag_gib"] else "-"
            ep = str(r["epoch"] or "-")
            L.append(f"{r['coin']:<8} {str(r['algo'])[:14]:<14} {ep:>6} {dg:>8} "
                     f"{r['rigs_33']:>10.1f} {r['rigs_51']:>10.1f}")
    else:
        L.append("nothing minable")
    if res["blocked_dag"]:
        L += ["", f"BLOCKED BY DAG ({len(res['blocked_dag'])}) — no hashrate fixes these:"]
        for r in res["blocked_dag"]:
            L.append(f"  {r['coin']:<8} {str(r['algo'])[:12]:<12} epoch {r['epoch']:<5} DAG {r['dag_gib']:6.2f} GiB")
    if res["blocked_unmeasured_algo"]:
        L += ["", f"BLOCKED BY UNMEASURED ALGO ({len(res['blocked_unmeasured_algo'])}): "
                  + ", ".join(res["blocked_unmeasured_algo"])]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description="GPU mining feasibility by epoch DAG size")
    ap.add_argument("--vram", nargs="+", type=float, default=[6.0],
                    help="VRAM in GB (one or more)")
    ap.add_argument("--json", action="store_true", help="emit JSON instead of a table")
    ap.add_argument("--wtm", default=WTM)
    ap.add_argument("--ledger", default=LED)
    a = ap.parse_args()
    wtm = json.load(open(a.wtm))["coins"]
    led = json.load(open(a.ledger))["algos"]
    out = [analyse(v, wtm, led) for v in a.vram]
    if a.json:
        print(json.dumps(out if len(out) > 1 else out[0], indent=1))
    else:
        for r in out:
            print(render(r)); print()


if __name__ == "__main__":
    main()
