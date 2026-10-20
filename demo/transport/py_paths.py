"""(b) In-process Python: per-call function and numpy vectorized.

Also runs negative controls (mutants) that the checker must flag.
Run: python3 py_paths.py   (from demo/transport)
"""
import time
import numpy as np
from common import (exhaustive, random_states, ref_float, decide_np, decide_one,
                    emit, stats_fields)

REPS = 5


def timed(fn, reps=REPS):
    out, times = None, []
    for _ in range(reps):
        t0 = time.perf_counter()
        out = fn()
        times.append(time.perf_counter() - t0)
    return out, times


ex = exhaustive()
ref_ex = ref_float(ex)

# ---- (b1) per-call Python function, one call per state -----------------------------
ex_list = [int(v) for v in ex]
got_ex = np.array([decide_one(s) for s in ex_list], dtype=bool)
mism_ex = int((got_ex != ref_ex).sum())

N_CALL = 1 << 20
xs = random_states(N_CALL, seed=11)
xs_list = [int(v) for v in xs]
ref_x = ref_float(xs)


def percall_run():
    return [decide_one(s) for s in xs_list]


outs, times = timed(percall_run)
# verify the list returned by the last timed run (verification is outside the timed region)
mism_rand = int((np.array(outs, dtype=bool) != ref_x).sum())
emit({"path": "py_percall_function", "n_array": N_CALL,
      **stats_fields(times, N_CALL, N_CALL),
      "mismatch_exhaustive": mism_ex, "mismatch_random": mism_rand,
      "checked_outputs": N_CALL + 65536})

# ---- (b2) numpy vectorized ----------------------------------------------------------
got_ex_np = decide_np(ex)
mism_ex_np = int((got_ex_np != ref_ex).sum())

N_VEC = 1 << 24
xv = random_states(N_VEC, seed=12)
ref_v = ref_float(xv)
outs_v, times_v = timed(lambda: decide_np(xv), reps=7)
mism_rand_v = int((outs_v != ref_v).sum())
emit({"path": "py_numpy_vectorized", "n_array": N_VEC,
      **stats_fields(times_v, N_VEC, 1),
      "mismatch_exhaustive": mism_ex_np, "mismatch_random": mism_rand_v,
      "checked_outputs": N_VEC + 65536})

# ---- negative controls: the checker must be able to fail ---------------------------
def mut_blk_ignored(states):
    s = np.asarray(states).astype(np.int32)
    t = s & 127
    r = (s >> 7) & 127
    Z = 40 * t - 32 * r - 1143
    return Z > 0


def mut_const(c):
    return lambda states: decide_np(states, const=c)


# Z is always = 1 (mod 8), so Z in {..., -7, 1, 9, ...}. A +2 shift (const -1141) flips nothing:
# an equivalent mutant, expected 0. A +8 shift (const -1135) flips Z=-7 to +1: must be detected.
for name, fn, expect in [("neg_control_blk_ignored", mut_blk_ignored, "nonzero"),
                         ("neg_control_const_minus1135", mut_const(-1135), "nonzero"),
                         ("equiv_control_const_minus1141", mut_const(-1141), "zero (equivalent)")]:
    m = int((fn(ex) != ref_ex).sum())
    emit({"path": name, "mismatch_exhaustive": m, "expected": expect})
