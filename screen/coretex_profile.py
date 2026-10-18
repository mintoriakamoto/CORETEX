#!/usr/bin/env python3
"""coretex-profile — per-coin kernel spec, derived from measurement.

A per-coin LUT kernel does not work. The measured 3.77x needs M>=16 thresholds per
row; a single chain has M=1, where this same LUT measured 0.16x -- six times slower
than a direct compare. So the per-coin artefacts that matter are:

  1. the hash kernel   (per ALGORITHM, not per coin -- it is the math)
  2. the DAG plan      (per coin: epoch, size, whether it fits at all)
  3. the decision path  (shared across coins, M>=16 only)

This emits 1-3 for every coin we have data on, and says plainly when the answer is
"you cannot run this".
"""
import argparse, json, sys

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
from lib.coinmodel import (  # noqa: E402
    dag_bytes, epoch_for, usable_bytes, algo_family,
    FAMILY_DAG, FAMILY_PERMUTATION, FAMILY_GRAPH, FAMILY_DATASET,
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
MAP = {k.lower(): v for k, v in MAP_RAW.items()}


def spec_for(coin, algo, v, ent, usable):
    """Return a per-coin kernel spec."""
    hs, unit = ent.get("hs"), ent.get("unit")
    power = None
    if ent.get("note") and " W" in ent["note"]:
        try: power = float(ent["note"].split(" W")[0].split(",")[-1].strip())
        except Exception: power = None

    s = {"coin": coin, "algo": algo, "hash_kernel": algo or "unknown",
         "lut_applicable": False, "lut_reason": "M=1 per chain; measured 0.16x at M=1"}

    # 1. can it run at all
    if algo_family(algo) == FAMILY_DAG and v.get("last_block"):
        epoch = v["last_block"] // 7500
        d = dag_bytes(epoch)
        s.update({"epoch": epoch, "dag_gib": round(d/2**30, 2),
                  "dag_fits": d < usable})
        if d >= usable:
            s.update({"runnable": False,
                      "verdict": f"DAG {d/2**30:.2f} GiB exceeds {usable/2**30:.2f} GiB usable",
                      "kernel_work": "none - memory wall, not compute"})
            return s
    else:
        s.update({"epoch": None, "dag_gib": None, "dag_fits": True})

    # 2. do we have a number
    if not hs or unit != "H/s":
        s.update({"runnable": None,
                  "verdict": f"hashrate unmeasured ({unit or 'none'})",
                  "kernel_work": "measure before optimizing"})
        return s

    # 3. where is the time going
    s.update({"runnable": True, "measured_hs": hs,
              "measured_mhs": round(hs/1e6, 2), "power_w": power,
              "verdict": f"runnable, {hs/1e6:.2f} MH/s measured"})
    eff = (hs/1e6/power) if power else None
    if algo_family(algo) == FAMILY_PERMUTATION:
        s.update({"bottleneck": "compute (hash permutation)",
                  "kernel_work": f"unroll/vectorise {algo}; no table applies",
                  "decision_path": "direct compare, one target"})
    elif algo_family(algo) == FAMILY_DAG:
        s.update({"bottleneck": "memory (epoch DAG reads)",
                  "kernel_work": "DAG residency + access pattern; keep epoch in VRAM, never re-read",
                  "decision_path": "direct compare, one target"})
    elif algo_family(algo) == FAMILY_GRAPH:
        s.update({"bottleneck": "graph search (not hashing)",
                  "kernel_work": "graph traversal; throughput is graphs/sec, never compare to a hash rate",
                  "decision_path": "direct compare, one target"})
    elif algo_family(algo) == FAMILY_DATASET:
        s.update({"bottleneck": "dataset/scratchpad residency",
                  "kernel_work": "keep the dataset resident; size gate decides runnable",
                  "decision_path": "direct compare, one target"})
    else:
        s.update({"bottleneck": "unknown", "kernel_work": "profile first",
                  "decision_path": "direct compare, one target"})
    if eff is not None:
        s["mhs_per_w"] = round(eff, 3)
        if algo_family(algo) == FAMILY_DAG and eff < 0.5:
            s["bottleneck"] = "memory (epoch DAG reads) - low Mh/s/W confirms it"
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vram", type=float, default=6.0)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    usable = usable_bytes(a.vram)
    wtm = json.load(open(WTM))["coins"]
    led = json.load(open(LED))["algos"]

    specs = []
    for name, v in wtm.items():
        tag = (v.get("tag") or "").upper()
        algo = v.get("algorithm")
        if not tag or tag.startswith("NICEHASH"): continue
        key = MAP.get((algo or "").lower())
        specs.append(spec_for(tag, algo, v, led.get(key) or {}, usable))
    specs.sort(key=lambda s: (s.get("runnable") is not True, s.get("measured_mhs") or 0))

    if a.json:
        print(json.dumps(specs, indent=1)); return

    print(f"VRAM {a.vram:g} GB -> {usable/2**30:.2f} GiB usable\n")
    for s in specs:
        flag = {True:"OK  ", None:"MEAS", False:"DEAD"}[s["runnable"]]
        print(f"[{flag}] {s['coin']:<8} {str(s['algo'])[:15]:<15} {s['verdict']}")
        if s["runnable"]:
            print(f"         {s['measured_mhs']:>9.2f} MH/s   {s['bottleneck']}")
            print(f"         kernel : {s['kernel_work']}")
            print(f"         decide : {s['decision_path']}")


if __name__ == "__main__":
    main()
