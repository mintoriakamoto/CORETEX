# Copyright (c) 2026 Jonathan Cook. Sweep OpenMP chunk size for the count-only kernel; keep only exact candidates.
import json, subprocess, sys, re, os
HERE = os.path.dirname(os.path.abspath(__file__))
prof = json.load(open(os.path.join(HERE, "hardware_profile.json")))
l2 = prof["cpu"]["caches_bytes"].get("L2", 1 << 20)
# candidate chunks in 32-lane blocks: from one L1-line-friendly block up to a per-thread L2-sized span
cands = sorted({c for c in [64, 256, 1024, 4096, 16384, 65536, max(1, (l2 // 2) // 64)]})
results = []
for chunk in cands:
    exe = os.path.join(HERE, f"vp_{chunk}")
    subprocess.run(["gcc", "-O3", "-march=native", "-mprefer-vector-width=512", "-fopenmp",
                    f"-DCHUNK={chunk}", os.path.join(HERE, "vecprod_tunable.c"), "-o", exe], check=True)
    out = subprocess.run([exe, "27", "5"], capture_output=True, text=True, env={**os.environ, "OMP_NUM_THREADS": str(prof["cpu"]["logical_cpus"])}).stdout
    exact = "count MATCH" in out
    m = re.search(r"([\d.]+)e9/s", out)
    rate = float(m.group(1)) if m else 0.0
    results.append({"chunk_blocks": chunk, "rate_e9": rate, "exact": exact})
    os.remove(exe)
    print(f"chunk={chunk:>6}  {rate:7.2f}e9/s  exact={exact}", flush=True)
kept = [r for r in results if r["exact"]]
best = max(kept, key=lambda r: r["rate_e9"]) if kept else None
profile = {"hardware": prof, "sweep": results, "selected": best,
           "rule": "selected = fastest chunk among exact candidates; no candidate kept without MATCH"}
json.dump(profile, open(os.path.join(HERE, "tuned_profile.json"), "w"), indent=1)
print("SELECTED:", best)
sys.exit(0 if best else 1)
