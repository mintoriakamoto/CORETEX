"""Client for the raw TCP binary path (e). Works with tcp_py_server.py or tcp_server (C).

Correctness: an exhaustive 65,536-state request first, then every timed response is
unpacked and compared bit-by-bit to the float64 reference.
Timing: for each batch size n, total states per run fixed; best-of-REPS.

Run: python3 tcp_client.py PORT LABEL     (LABEL e.g. tcp_binary_py or tcp_binary_c)
"""
import socket
import struct
import sys
import time
import numpy as np
from common import exhaustive, random_states, ref_float, emit, stats_fields

port = int(sys.argv[1])
label = sys.argv[2]
REPS = 5
TOTAL = 1 << 23  # 8,388,608 states per timed run

sock = None
for _ in range(100):
    try:
        sock = socket.create_connection(("127.0.0.1", port))
        break
    except OSError:
        time.sleep(0.1)
if sock is None:
    raise SystemExit("server not reachable")
sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)


def exchange(msg, nb):
    sock.sendall(msg)
    rbuf = bytearray(nb)
    mv = memoryview(rbuf)
    got = 0
    while got < nb:
        k = sock.recv_into(mv[got:nb])
        if k == 0:
            raise EOFError
        got += k
    return bytes(rbuf)


def check_bits(resp, ref):
    bits = np.unpackbits(np.frombuffer(resp, dtype=np.uint8), bitorder="little")[: len(ref)]
    return int((bits.astype(bool) != ref).sum())


# exhaustive correctness request
ex = exhaustive()
ref_ex = ref_float(ex)
msg = struct.pack("<I", len(ex)) + ex.astype("<u2").tobytes()
mism_ex = check_bits(exchange(msg, len(ex) // 8), ref_ex)

for n in (1000, 10000, 100000, 1000000, 4000000):
    reps = TOTAL // n
    xs = random_states(n, seed=40 + n % 97)
    ref = ref_float(xs)
    msg = struct.pack("<I", n) + xs.astype("<u2").tobytes()
    nb = (n + 7) // 8
    times, resps = [], []
    for _ in range(REPS):
        keep = []
        t0 = time.perf_counter()
        for _r in range(reps):
            keep.append(exchange(msg, nb))
        times.append(time.perf_counter() - t0)
        resps.append(keep)
    mism_rand = 0
    for keep in resps:
        for resp in keep:
            mism_rand += check_bits(resp, ref)
    emit({"path": f"{label}_n{n}", "n_array": n, "batch": n,
          **stats_fields(times, reps * n, reps),
          "mismatch_exhaustive": mism_ex, "mismatch_random": mism_rand,
          "checked_outputs": 65536 + REPS * TOTAL})

sock.sendall(struct.pack("<I", 0))
sock.close()
