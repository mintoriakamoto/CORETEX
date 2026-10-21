# Copyright (c) 2026 Jonathan Cook. Hardware profile for CORETEX kernels.
# Reads what the OS exposes. Anything not readable is reported as "unknown", never guessed.
import glob, json, os, re, shutil, subprocess

def _read(p):
    try:
        with open(p) as f: return f.read().strip()
    except OSError: return None

def _size_bytes(s):
    m = re.fullmatch(r"(\d+)([KMG]?)", s or "")
    if not m: return None
    return int(m.group(1)) * {"": 1, "K": 1024, "M": 1 << 20, "G": 1 << 30}[m.group(2)]

def cpu_profile():
    caches = {}
    for d in sorted(glob.glob("/sys/devices/system/cpu/cpu0/cache/index*")):
        lvl, typ, size = _read(f"{d}/level"), _read(f"{d}/type"), _size_bytes(_read(f"{d}/size"))
        if lvl and typ in ("Data", "Unified"):
            caches[f"L{lvl}" + ("d" if typ == "Data" else "")] = size
    flags = set()
    info = _read("/proc/cpuinfo") or ""
    m = re.search(r"^flags\s*:\s*(.*)$", info, re.M)
    if m: flags = set(m.group(1).split())
    model = re.search(r"^model name\s*:\s*(.*)$", info, re.M)
    return {
        "model": model.group(1) if model else "unknown",
        "logical_cpus": os.cpu_count(),
        "caches_bytes": caches,
        "simd": {k: (k in flags) for k in ["avx2", "avx512f", "avx512bw", "avx512vl",
                                              "avx512_vnni", "avx512_vpopcntdq"]},
        "lane_popcount_native": "avx512_vpopcntdq" in flags,   # predicts the R3 result
    }

def gpu_profile():
    if not shutil.which("nvidia-smi"):
        return {"present": False, "reason": "nvidia-smi not found"}
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total,clocks.max.sm,clocks.max.mem",
                              "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=20).stdout
    except (subprocess.SubprocessError, OSError) as e:
        return {"present": True, "error": str(e)}
    cards = []
    for line in out.strip().splitlines():
        name, mem, sm, mclk = [x.strip() for x in line.split(",")]
        cards.append({"name": name, "mem_mib": int(mem), "sm_clock_max_mhz": int(sm), "mem_clock_max_mhz": int(mclk)})
    return {"present": True, "cards": cards}

if __name__ == "__main__":
    prof = {"cpu": cpu_profile(), "gpu": gpu_profile()}
    print(json.dumps(prof, indent=1))
