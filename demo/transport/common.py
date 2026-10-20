"""Shared reference and kernel definitions for the transport ladder.

State = 16-bit: t = bits 0-6, r = bits 7-13, blk = bits 14-15.
Float spec (NUMBERS.md section 1): z = -0.9 + 4.0*(t/127) - 3.2*(r/127); approve iff z > 0 and blk == 0.
Integer form (NUMBERS.md section 1): Z = -1143 + 40*t - 32*r; approve iff Z > 0 and blk == 0.
"""
import json
import numpy as np

SEED = 20261019


def exhaustive():
    """All 65,536 states, in order."""
    return np.arange(65536, dtype=np.uint16)


def random_states(n, seed=SEED):
    return np.random.default_rng(seed).integers(0, 65536, size=n, dtype=np.uint16)


def ref_float(states):
    """Independent reference: float64 evaluation of the float spec. Not the integer kernel."""
    s = np.asarray(states).astype(np.int64)
    t = (s & 127).astype(np.float64)
    r = ((s >> 7) & 127).astype(np.float64)
    blk = s >> 14
    z = -0.9 + 4.0 * (t / 127.0) - 3.2 * (r / 127.0)
    return (z > 0.0) & (blk == 0)


def decide_np(states, const=-1143):
    """Vectorized integer kernel (numpy). const is only changed by the negative control."""
    s = np.asarray(states).astype(np.int32)
    t = s & 127
    r = (s >> 7) & 127
    blk = s >> 14
    Z = (40 * t - 32 * r) + const
    return (Z > 0) & (blk == 0)


def decide_one(s, const=-1143):
    """Per-call scalar integer kernel (pure Python). s is a Python int."""
    t = s & 127
    r = (s >> 7) & 127
    return (40 * t - 32 * r + const > 0) and (s >> 14) == 0


def emit(rec):
    print(json.dumps(rec), flush=True)


def stats_fields(rep_s, decisions_per_rep, requests_per_rep):
    return {"rep_s": [round(x, 9) for x in rep_s],
            "decisions_per_rep": int(decisions_per_rep),
            "requests_per_rep": int(requests_per_rep)}
