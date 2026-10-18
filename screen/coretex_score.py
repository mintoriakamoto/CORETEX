
"""coretex_score.py — final scoring with the filter that actually gates mining: DAG size.

Hashrate alone is meaningless if the epoch DAG does not fit in VRAM. Ethash-family
DAG = 1 GiB + epoch*8 MiB; epoch = block_height // 7500 (KawPow/Ethash chains here).
"""
import json

WTM   = "/tmp/wtm.json"
LED   = "/home/nitro/coins/attack_surface/measured_hashrates.json"
REACH = "/home/nitro/coins/attack_surface/reachable.json"
OUT   = "/home/nitro/coretex/results/final_scores.json"

USABLE = 5.7e9          # RTX 4050 6 GB, realistic after driver/context overhead
DAG_ALGOS = {"Ethash","Etchash","KawPow","ProgPow","ProgPowZ","EvrProgPow",
             "FiroPow","MeowPow","EthashB3","Ubqhash","OctaSpace"}

MAP = {"KarlsenHashV2":"Karlsenhashv2","Etchash":"Etchash","FishHash":"FishHash",
       "NexaPow":"NexaPow","BeamHashIII":"BeamHashIII","Ethash":"Ethash",
       "Sha3x-Tari":"Sha3x","SHA3x":"Sha3x","Cuckaroo29":"Cuckaroo29",
       "Autolykos":"Autolykos","Octopus":"Octopus","ZelHash":"ZelHash",
       "HeavyHash-Pyrin":"HeavyHash-Pyrin","SHA256-GRAM":"SHA256-GRAM",
       "Blake3-Alephium":"Aleph","Sha512/256D":"Radiant","EthashB3":"EthashB3",
       "Ubqhash":"Ubqhash","Cuckatoo32":"Cuckatoo32","KawPow":"KawPow",
       "ProgPow":None,"ProgPowZ":None,"EvrProgPow":None,"FiroPow":None,
       "Qhash":None,"QPoW":None,"MeowPow":None,"Blake3DCR":None,
       "Xelishashv3":None,"CryptoNightGPU":None,"DynexSolve":None,
       "Verthash":None,"Abelhash":None,"Pearl":None,"CuckooCycle":None}


def dag_bytes(epoch): return 1073741824 + epoch * 8388608


def main():
    wtm = json.load(open(WTM))["coins"]
    led = json.load(open(LED))["algos"]
    reach = json.load(open(REACH))
    before = {c["coin"] for c in reach["scored"]}

    by_tag = {}
    for k, v in wtm.items():
        t = (v.get("tag") or "").upper()
        if t: by_tag.setdefault(t, []).append(v)

    pool = []
    for c in reach["scored"]:
        lb = None
        for v in by_tag.get((c["coin"] or "").upper(), []):
            if v.get("last_block"): lb = v["last_block"]; break
        pool.append({"coin": c["coin"], "algorithm": c["algorithm"],
                     "nethash": c.get("nethash_hs"), "hs": c.get("measured_hs"),
                     "last_block": lb, "pre": True})
    for u in (reach.get("unmeasured") or []):
        if not isinstance(u, dict): continue
        t = (u.get("coin") or "").upper()
        for v in by_tag.get(t, []):
            algo = v.get("algorithm")
            key = MAP.get(algo, "MISS")
            if key in (None, "MISS"): continue
            hs = (led.get(key) or {}).get("hs")
            if not hs or (led.get(key) or {}).get("unit") != "H/s": continue
            if not v.get("nethash"): continue
            pool.append({"coin": t, "algorithm": algo, "nethash": v["nethash"],
                         "hs": hs, "last_block": v.get("last_block"), "pre": False})

    rows = []
    for r in pool:
        algo = r["algorithm"] or ""
        dag = None; fits = True; epoch = None
        if algo in DAG_ALGOS and r.get("last_block"):
            epoch = r["last_block"] // 7500
            dag = dag_bytes(epoch)
            fits = dag < USABLE
        r2 = dict(r); r2.update({"epoch": epoch, "dag_gib": (dag/2**30 if dag else None),
                                 "dag_fits": fits})
        if fits and r["nethash"] and r["hs"]:
            r2["rigs_33"] = r["nethash"]/3.0/r["hs"]
            r2["rigs_51"] = r["nethash"]*0.51/r["hs"]
        else:
            r2["rigs_33"] = None; r2["rigs_51"] = None
        rows.append(r2)

    rows.sort(key=lambda x: (x["rigs_33"] is None, x["rigs_33"] or 0))
    print(f"{'coin':<7} {'algo':<13} {'epoch':>6} {'DAG GiB':>8} {'fits':>5} {'rigs33':>11}")
    for r in rows:
        print(f"{r['coin']:<7} {str(r['algorithm'])[:13]:<13} {str(r['epoch'] or '-'):>6} "
              f"{(f'{r["dag_gib"]:.2f}' if r['dag_gib'] else '-'):>8} "
              f"{'yes' if r['dag_fits'] else 'NO':>5} "
              f"{(f'{r["rigs_33"]:.1f}' if r['rigs_33'] else 'impossible'):>11}")

    json.dump(rows, open(OUT,"w"), indent=1)
    ok = [r for r in rows if r["rigs_33"]]
    print(f"\nminable on this card: {len(ok)} of {len(rows)}    wrote {OUT}")


if __name__ == "__main__":
    main()
