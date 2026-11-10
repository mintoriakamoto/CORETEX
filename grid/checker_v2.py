"""Trip checker v2. Honest evaluation: thresholds fit on TRAIN files only (1-10),
scored on TEST files (11-15). Baseline is causal-free: the global normal median
from train files, not each file's own median (which peeks at future rows).

Rule: allow a trip only if at least K_MIN relays show a fault signature
(|DF| or current deviation from global normal baseline above threshold).
Requiring agreement across relays is the multi-feature check.
"""
from __future__ import annotations
import numpy as np
from grid import interlock as il
from grid.run_experiments import TRAIN_FILES, TEST_FILES, split

RELAYS = ("R1", "R2", "R3", "R4")
K_MIN = 2
Q = 99.5

def fit(train, cols):
    normal = train[train.scenario == il.NORMAL_SCENARIO]
    thr = {}
    for r in RELAYS:
        icols = [c for c in cols if c.startswith(f"{r}-PM") and c.endswith(":I")]
        base = normal[icols].median()
        thr[r] = {"icols": icols, "base": base,
                  "df": float(np.nanpercentile(np.abs(normal[f"{r}:DF"]), Q)),
                  "dev": float(np.nanpercentile(np.abs(normal[icols] - base).max(axis=1), Q))}
    return thr

def relay_votes(data, thr):
    votes = np.zeros((len(data), len(RELAYS)), dtype=bool)
    for j, r in enumerate(RELAYS):
        t = thr[r]
        df = np.abs(data[f"{r}:DF"].to_numpy()) > t["df"]
        dev = np.abs(data[t["icols"]] - t["base"]).max(axis=1).to_numpy() > t["dev"]
        votes[:, j] = df | dev
    return votes.sum(axis=1) >= K_MIN

def run(data, cols):
    thr = fit(split(data, TRAIN_FILES), cols)
    test = split(data, TEST_FILES)
    allow = relay_votes(test, thr)
    s = test.scenario.to_numpy()
    fault, maint = np.isin(s, list(il.NATURAL_SCENARIOS)), np.zeros(len(s), bool)
    attack = np.isin(s, [x for f in il.ATTACK_FAMILIES.values() for x in f])
    normal = s == il.NORMAL_SCENARIO
    return {"legit_fault_trips_allowed": float(allow[fault].mean()),
            "attack_trips_allowed": float(allow[attack].mean()),
            "normal_forged_trips_allowed": float(allow[normal].mean()),
            "n": {"fault": int(fault.sum()), "attack": int(attack.sum()), "normal": int(normal.sum())}}
