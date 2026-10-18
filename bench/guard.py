#!/usr/bin/env python3
"""Contamination guard: refuse to trust a GPU measurement taken on a busy card.

Every number in this project rests on the assumption the GPU was idle. Nothing enforced
it, and on 2026-10-18 a miner (wildrig-multi) was found at 100% utilisation with two
benchmarks already taken. This makes the assumption checkable.

Usage:
    python3 guard.py status            # one-shot report
    python3 guard.py watch  <cmd...>   # run cmd, verify idle before and after
    python3 guard.py assert-idle       # exit 1 if contended
"""
import subprocess, sys, time

QUERY = "utilization.gpu,clocks.sm,clocks.mem,power.draw,memory.used"

def sample():
    out = subprocess.run(
        ["nvidia-smi", f"--query-gpu={QUERY}", "--format=csv,noheader,nounits"],
        capture_output=True, text=True).stdout.strip()
    util, sm, mem, pw, used = [x.strip() for x in out.split(",")]
    procs = subprocess.run(
        ["nvidia-smi", "--query-compute-apps=pid,process_name,used_memory",
         "--format=csv,noheader"], capture_output=True, text=True).stdout.strip()
    # nvidia-smi emits "No devices were found" / "No running processes found" when idle;
    # those are status strings, not processes.
    junk = ("no devices", "no running processes", "not found")
    real = [p for p in procs.splitlines()
            if p.strip() and not any(j in p.lower() for j in junk)]
    return dict(util=float(util), sm=int(sm), mem=int(mem), power=float(pw),
                used=int(used), procs=real)

def report(s, label):
    print(f"[{label}] util={s['util']:.0f}%  sm={s['sm']} MHz  mem={s['mem']} MHz  "
          f"power={s['power']:.1f} W  vram={s['used']} MiB")
    for p in s["procs"]:
        print(f"         compute app: {p}")
    return s

def is_idle(s, max_util=5.0, max_vram=200):
    return s["util"] <= max_util and s["used"] <= max_vram and not s["procs"]

def cmd_status():
    s = report(sample(), "status")
    print("IDLE" if is_idle(s) else "CONTENDED — measurements from this state are not trustworthy")

def cmd_assert_idle():
    s = sample()
    if not is_idle(s):
        report(s, "CONTENDED")
        print("\nREFUSING: the GPU is busy. Stop the compute app(s) above, then re-measure.")
        print("A benchmark taken now measures the miner and the kernel together.")
        sys.exit(1)
    print("GPU idle — safe to measure")

def cmd_watch(argv):
    before = sample()
    if not is_idle(before):
        report(before, "PRE-CONTENDED")
        print("\nREFUSING to run: the GPU was already busy before the command started.")
        sys.exit(1)
    report(before, "pre")
    t0 = time.time()
    rc = subprocess.run(argv).returncode
    after = sample()
    report(after, "post")
    print(f"elapsed {time.time()-t0:.1f}s, exit {rc}")
    if not is_idle(after):
        print("WARNING: GPU was busy after the run — another process may have started mid-measurement")
    return rc

if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "status":       cmd_status()
    elif a[0] == "assert-idle":         cmd_assert_idle()
    elif a[0] == "watch":               sys.exit(cmd_watch(a[1:]))
    else:
        print(__doc__); sys.exit(2)
