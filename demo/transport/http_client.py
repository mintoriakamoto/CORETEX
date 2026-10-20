"""Keep-alive HTTP client for (c) per-request and (d) batch-of-N paths.

Every response is checked against the float64 reference. Timing excludes the check.
Run: python3 http_client.py PORT
"""
import sys
import json
import time
import socket
import http.client
import numpy as np
from common import exhaustive, random_states, ref_float, emit, stats_fields

port = int(sys.argv[1]) if len(sys.argv) > 1 else 18080


def connect():
    last = None
    for _ in range(100):
        try:
            c = http.client.HTTPConnection("127.0.0.1", port, timeout=60)
            c.connect()
            c.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            return c
        except OSError as e:
            last = e
            time.sleep(0.1)
    raise SystemExit(f"server not reachable: {last}")


conn = connect()


def post(path, obj):
    conn.request("POST", path, body=json.dumps(obj),
                 headers={"Content-Type": "application/json"})
    r = conn.getresponse()
    return json.loads(r.read())


REPS = 5

# ---- (c) one decision per HTTP request ------------------------------------------------
ex = exhaustive()
ref_ex = ref_float(ex)
got = np.array([post("/v1/decide", {"state": int(s)})["approve"] for s in ex], dtype=bool)
mism_ex = int((got != ref_ex).sum())

N_C = 20000
xc = random_states(N_C, seed=21)
xc_list = [int(v) for v in xc]
ref_c = ref_float(xc)
times, mism_rand = [], 0
for _ in range(REPS):
    t0 = time.perf_counter()
    res = [post("/v1/decide", {"state": s})["approve"] for s in xc_list]
    times.append(time.perf_counter() - t0)
    mism_rand += int((np.array(res, dtype=bool) != ref_c).sum())
emit({"path": "http_per_request", "n_array": N_C,
      **stats_fields(times, N_C, N_C),
      "mismatch_exhaustive": mism_ex, "mismatch_random": mism_rand,
      "checked_outputs": 65536 + REPS * N_C})

# ---- (d) batch of N states per HTTP request ---------------------------------------------
TOTAL = 1_000_000
for B in (1000, 10000, 100000):
    xb = random_states(TOTAL, seed=30 + B)
    ref_b = ref_float(xb)
    chunks = [xb[i:i + B].tolist() for i in range(0, TOTAL, B)]
    times, mism_rand = [], 0
    for _ in range(REPS):
        t0 = time.perf_counter()
        res = []
        for ch in chunks:
            res.extend(post("/v1/decide/batch", {"states": ch})["approve"])
        times.append(time.perf_counter() - t0)
        mism_rand += int((np.array(res, dtype=bool) != ref_b).sum())
    mism_ex = None
    if B == 10000:
        got = []
        for i in range(0, 65536, B):
            got.extend(post("/v1/decide/batch", {"states": ex[i:i + B].tolist()})["approve"])
        mism_ex = int((np.array(got, dtype=bool) != ref_ex).sum())
    emit({"path": f"http_batch_{B}", "n_array": TOTAL, "batch": B,
          **stats_fields(times, TOTAL, len(chunks)),
          "mismatch_exhaustive": mism_ex, "mismatch_random": mism_rand,
          "checked_outputs": TOTAL * REPS + (65536 if mism_ex is not None else 0)})
