"""Turn raw JSON lines into the ladder table, ratios and per-request overhead fits.

Usage: python3 summarize.py results/results.jsonl results/mutant.jsonl
Reads only the files given. Prints plain text.
"""
import json
import sys
import numpy as np

recs = []
for path in sys.argv[1:2]:
    recs += [json.loads(l) for l in open(path) if l.strip()]
mut = [json.loads(l) for l in open(sys.argv[2]) if l.strip()] if len(sys.argv) > 2 else []
py_neg = [r for r in recs if r["path"].startswith(("neg_control", "equiv_control"))]
recs = [r for r in recs if not r["path"].startswith(("neg_control", "equiv_control"))]

by = {r["path"]: r for r in recs}


def rates(r):
    rep = np.array(r["rep_s"])
    best, med, worst = rep.min(), np.median(rep), rep.max()
    d = r["decisions_per_rep"]
    return {"best": d / best, "median": d / med, "worst": d / worst,
            "spread_worst_over_best": worst / best,
            "us_per_request_best": best / r["requests_per_rep"] * 1e6}


mism_total = {}
for r in recs:
    m = [r.get("mismatch_exhaustive"), r.get("mismatch_random"), r.get("mismatch_bits_vs_u8")]
    mism_total[r["path"]] = sum(x for x in m if x is not None)

print("== correctness (mismatches vs float64 reference; must be 0) ==")
for r in recs:
    print(f"  {r['path']:<24} exhaustive={r.get('mismatch_exhaustive')} random={r.get('mismatch_random')} "
          f"bits_vs_u8={r.get('mismatch_bits_vs_u8', '-')} checked={r.get('checked_outputs', r.get('checked_outputs'))}")
for r in py_neg:
    print(f"  CONTROL {r['path']}: exhaustive mismatches={r['mismatch_exhaustive']} (expected {r['expected']})")
for r in mut:
    print(f"  CONTROL inproc const={r.get('const')} {r['path']}: exhaustive={r['mismatch_exhaustive']} "
          f"random={r['mismatch_random']} (expected nonzero)")

print("\n== throughput (decisions/s; spread = worst/best over reps) ==")
print(f"  {'path':<26}{'best dec/s':>14}{'median dec/s':>15}{'spread':>8}{'us/req (best)':>15}")
rows = []
for r in recs:
    if "rep_s" not in r:
        continue
    x = rates(r)
    rows.append((r["path"], x))
    print(f"  {r['path']:<26}{x['best']:>14.4g}{x['median']:>15.4g}{x['spread_worst_over_best']:>8.2f}"
          f"{x['us_per_request_best']:>15.4g}")

base = by["inproc_c_u8_n67108864"]
base_rate = rates(base)["best"]
print(f"\n== ladder: ratio of in-process C u8 ({base_rate:.4g} dec/s, n={base['n_array']}) to each path ==")
for name, x in rows:
    print(f"  {name:<26} {base_rate / x['best']:>12.4g}x slower   ({x['best']:.4g} dec/s)")

print("\n== per-request overhead: linear fit t_request(n) = a + b*n, best times ==")
for fam, keys in [("http_batch", [k for k in by if k.startswith("http_batch_")]),
                  ("tcp_binary_py", [k for k in by if k.startswith("tcp_binary_py_n")]),
                  ("tcp_binary_c", [k for k in by if k.startswith("tcp_binary_c_n")])]:
    if len(keys) < 2:
        continue
    ns, ts = [], []
    for k in keys:
        r = by[k]
        ns.append(r["batch"])
        ts.append(min(r["rep_s"]) / r["requests_per_rep"])
    b, a = np.polyfit(np.array(ns, float), np.array(ts), 1)
    print(f"  {fam:<14} a (per-request overhead) = {a * 1e6:9.1f} us   b (per-state) = {b * 1e9:8.2f} ns  "
          f"points={list(zip(ns, [round(t*1e6,1) for t in ts]))}")
if "http_per_request" in by:
    x = rates(by["http_per_request"])
    print(f"  http_per_request   1 state/request: {x['best']:.4g} dec/s = {x['us_per_request_best']:.1f} us/request (best)")

print("\n== fleet ladder (NUMBERS.md section 4) for shape comparison ==")
fleet = [("POST /v1/decide (1/request)", 640.0), ("POST /v1/decide/batch (JSON)", 0.98e6),
         ("POST /v1/decide/binary (2 B/row)", 504e6), ("in-process kernel (CMP 170HX, count-only)", 522.23e9)]
prev = None
for name, v in fleet:
    step = f"  step x{v / prev:,.0f}" if prev else ""
    print(f"  {name:<42}{v:>14.4g}/s{step}")
    prev = v
print("  fleet (JSON batch)/(per-request) = 1531x, (binary)/(JSON batch) = 514x (as stated in NUMBERS.md)")
print("\n== this repo's ladder, same steps ==")
ladder = [("http_per_request", "1 state/request, JSON"),
          ("http_batch_10000", "10k states/request, JSON"),
          ("tcp_binary_py_n1000000", "1M states/request, binary, Python server"),
          ("tcp_binary_c_n1000000", "1M states/request, binary, C server"),
          ("inproc_c_u8_n67108864", "in-process C loop, u8 out, n=64M array"),
          ("inproc_c_u8_n1048576", "in-process C loop, u8 out, n=1M (cache)")]
prev = None
for k, desc in ladder:
    if k not in by:
        continue
    v = rates(by[k])["best"]
    step = f"  step x{v / prev:,.0f}" if prev else ""
    print(f"  {desc:<42}{v:>14.4g}/s{step}")
    prev = v
