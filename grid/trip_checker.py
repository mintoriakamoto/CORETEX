"""Trip-command checker: allow a trip only if the same relay's PMU data shows a fault.

Rule (fixed before measuring): for relay R, a trip is allowed when, in the window,
max |R:DF| (rate of change of frequency) or max current deviation from the file's
own baseline exceeds a threshold taken from normal-operation files only.
"""
from __future__ import annotations
import numpy as np
from grid import interlock as il

RELAYS = ("R1", "R2", "R3", "R4")

def current_cols(cols, relay):
    return [c for c in cols if c.startswith(f"{relay}-PM") and c.endswith(":I")]

def fit_thresholds(data, cols):
    """Per relay: DF and current-deviation thresholds from normal scenario (41) only."""
    normal = data[data.scenario == il.NORMAL_SCENARIO]
    out = {}
    for r in RELAYS:
        df = np.abs(normal[f"{r}:DF"].to_numpy())
        icols = current_cols(cols, r)
        base = normal[icols].median()
        dev = np.abs(normal[icols] - base).max(axis=1).to_numpy()
        out[r] = {"df": float(np.nanpercentile(df, 99.5)),
                  "dev": float(np.nanpercentile(dev, 99.5)), "icols": icols}
    return out

def fault_flags(data, thr):
    """Per row: True if any relay shows a fault signature. Baseline = file median."""
    flags = np.zeros(len(data), dtype=bool)
    for r, t in thr.items():
        df = np.abs(data[f"{r}:DF"].to_numpy()) > t["df"]
        base = data.groupby("file")[t["icols"]].transform("median")
        dev = np.abs(data[t["icols"]] - base).max(axis=1).to_numpy() > t["dev"]
        flags |= df | dev
    return flags

def evaluate(data, cols):
    thr = fit_thresholds(data, cols)
    flags = fault_flags(data, thr)
    labels = data.scenario.map(lambda s: "attack" if 15 <= s <= 20 else
                               ("fault" if s <= 6 else ("maint" if s in (13, 14) else
                               ("normal" if s == 41 else "other"))))
    rows = {}
    for k in ("fault", "maint", "normal", "attack"):
        m = (labels == k).to_numpy()
        rows[k] = {"n": int(m.sum()), "fault_signature_rate": float(flags[m].mean())}
    return thr, rows
