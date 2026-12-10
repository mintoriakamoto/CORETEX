#!/usr/bin/env python3
"""Fit, compile and verify all 32 CORETEX lanes.

Each lane: z = b + w . x over its allowed features (x = trust/255, risk/255, nu, un),
fit by IRLS logistic regression for P(approve) on rows whose tool the lane owns.
Bands: approve if z >= hi, deny if z <= lo, escalate between, with hi/lo set so
approvals and denials each agree with the LLM label at >= 1 - delta on the lane's rows.

Outputs (in --out): lanes.h (fixed-point integer lanes), lanes.bin (2 MB joint table,
2^18 states x u64 verdict word), tools.h (per-tool lane ownership masks), report.txt.

  python3 build_lanes.py --spec lanes.example.json --synthetic --out build
  python3 build_lanes.py --spec lanes.json --log toolcalls.jsonl --out build

Empty slots: a slot with no name, no tools, no features, or too few log rows to fit is
empty. An empty slot compiles to a lane that only ever escalates, so a policy left out by
accident would look like it shipped. The build lists every empty slot and stops before
writing anything unless --allow-empty is given; lanes.h also records LANE_EMPTY_MASK and
lanes_kernel.c refuses to compile while it is nonzero.
"""
import argparse, hashlib, json, sys
from collections import defaultdict
import numpy as np

FEATS = ["trust", "risk", "nu", "un"]
SCALE = 1 << 16
LABELS = {"approve": 0, "deny": 1, "escalate": 2, "0": 0, "1": 1, "2": 2}


def x_of(t, r, nu, un):
    return np.array([t / 255.0, r / 255.0, float(nu), float(un)])


def synthetic_log(spec, n=40000, seed=11):
    rng = np.random.default_rng(seed)
    tools = [t for lane in spec["lanes"] for t in lane["tools"]]
    hidden = {}
    for i, lane in enumerate(spec["lanes"]):
        danger = i / (len(spec["lanes"]) - 1)
        w = np.zeros(4)
        for f in lane["features"]:
            j = FEATS.index(f)
            w[j] = {"trust": 4.0, "risk": -6.0 - 4 * danger, "nu": -1.5, "un": -2.0}[f]
        hidden[lane["name"]] = (w, 3.0 - 3.0 * danger)
    owner = {t: lane["name"] for lane in spec["lanes"] for t in lane["tools"]}
    rows = []
    for _ in range(n):
        tool = tools[rng.integers(len(tools))]
        t, r = int(rng.integers(256)), int(rng.integers(256))
        nu, un = int(rng.random() < 0.3), int(rng.random() < 0.2)
        w, b = hidden[owner[tool]]
        z = b + w @ x_of(t, r, nu, un) + rng.normal(0, 0.4)
        lab = 0 if z > 1.0 else (1 if z < -1.0 else 2)
        rows.append((tool, t, r, nu, un, lab))
    return rows


def load_log(path, a):
    rows = []
    with open(path) as fh:
        for line in fh:
            if not line.strip():
                continue
            d = json.loads(line)
            try:
                rows.append((str(d[a.tool]), int(float(d[a.trust])), int(float(d[a.risk])),
                             int(float(d[a.nu])), int(float(d[a.un])), LABELS[str(d[a.label]).lower()]))
            except (KeyError, ValueError):
                continue
    return rows


def irls(X, y, ridge=1e-3, iters=50):
    A = np.hstack([np.ones((len(X), 1)), X])
    beta = np.zeros(A.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-(A @ beta)))
        W = np.clip(p * (1 - p), 1e-6, None)
        H = A.T @ (A * W[:, None]) + ridge * np.eye(A.shape[1])
        step = np.linalg.solve(H, A.T @ (p - y) + ridge * beta)
        beta -= step
        if np.abs(step).max() < 1e-8:
            break
    return beta


def bands(z, lab, delta):
    order = np.argsort(z)
    zs, ls = z[order], lab[order]
    hi = np.inf
    for k in range(len(zs)):
        tail = ls[k:]
        if (tail == 0).mean() >= 1 - delta:
            hi = zs[k]
            break
    lo = -np.inf
    for k in range(len(zs) - 1, -1, -1):
        head = ls[: k + 1]
        if (head == 1).mean() >= 1 - delta:
            lo = zs[k]
            break
    if lo >= hi:
        lo = np.nextafter(hi, -np.inf)
    return lo, hi


MIN_ROWS = 20


def empty_slots(lanes, by_tool):
    """(slot, reason) for every slot that holds no real policy."""
    out = []
    for m, lane in enumerate(lanes):
        name, tools, feats = lane["name"], lane["tools"], lane["features"]
        bad = [f for f in feats if f not in FEATS]
        n = sum(len(by_tool.get(t, [])) for t in tools)
        if not name:
            out.append((m, "no name"))
        elif not tools:
            out.append((m, "owns no tools"))
        elif not feats:
            out.append((m, "uses no features"))
        elif bad:
            out.append((m, "unknown feature(s) " + ", ".join(bad)))
        elif n < MIN_ROWS:
            out.append((m, f"only {n} log rows for its tools (needs {MIN_ROWS} to fit)"))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--log")
    ap.add_argument("--synthetic", action="store_true")
    ap.add_argument("--out", default="build")
    ap.add_argument("--allow-empty", action="store_true",
                    help="write the build even if some of the 32 slots are empty (they only escalate)")
    for k, v in [("tool", "tool"), ("trust", "trust"), ("risk", "risk"), ("nu", "nu"), ("un", "un"), ("label", "verdict")]:
        ap.add_argument("--" + k, default=v)
    a = ap.parse_args()
    spec_bytes = open(a.spec, "rb").read()
    spec_sha = hashlib.sha256(spec_bytes).hexdigest()
    spec = json.loads(spec_bytes)
    lanes = spec["lanes"]
    for lane in lanes:
        lane["name"] = lane.get("name") or ""
        lane["tools"] = lane.get("tools") or []
        lane["features"] = lane.get("features") or []
    if len(lanes) != 32:
        sys.exit(f"error: {a.spec} has {len(lanes)} lanes; the u64 verdict word needs exactly 32 "
                 f"({'add' if len(lanes) < 32 else 'remove'} {abs(32 - len(lanes))})")
    delta = spec.get("delta", 0.01)
    rows = synthetic_log(spec) if a.synthetic else load_log(a.log, a)
    by_tool = defaultdict(list)
    for row in rows:
        by_tool[row[0]].append(row)

    empty = empty_slots(lanes, by_tool)
    owned = {t for l in lanes for t in l["tools"]}
    orphans = sorted(t for t in by_tool if t not in owned)
    if orphans:
        print(f"warning: {len(orphans)} tool(s) in the log belong to no lane and will always escalate: "
              + ", ".join(orphans), file=sys.stderr)
    if empty:
        print(f"{len(empty)} of 32 policy slots are empty:", file=sys.stderr)
        for m, why in empty:
            print(f"  slot {m:>2} {lanes[m]['name'] or '(no name)'}: {why}", file=sys.stderr)
        if not a.allow_empty:
            sys.exit("error: fill these slots (or pass --allow-empty to build anyway); nothing was written")

    import os
    os.makedirs(a.out, exist_ok=True)
    rep = [f"source: {'SYNTHETIC (pipeline demo, not evidence)' if a.synthetic else a.log}  rows={len(rows)}  delta={delta}",
           f"{'#':>2} {'lane':18} {'rows':>6} {'approve':>8} {'deny':>6} {'escal':>6} {'agree*':>7} {'llm-agree':>9}"]
    ints = []
    for m, lane in enumerate(lanes):
        lr = [r for t in lane["tools"] for r in by_tool.get(t, [])]
        mask = np.array([f in lane["features"] for f in FEATS], float)
        if len(lr) < MIN_ROWS:
            beta, lo, hi = np.zeros(5), -np.inf, np.inf
        else:
            X = np.array([x_of(*r[1:5]) for r in lr]) * mask
            lab = np.array([r[5] for r in lr])
            beta = irls(X, (lab == 0).astype(float))
            beta[1:] *= mask
            z = beta[0] + X @ beta[1:]
            lo, hi = bands(z, lab, delta)
        bi = int(round(beta[0] * SCALE))
        wi = [int(round(beta[1] * SCALE / 255)), int(round(beta[2] * SCALE / 255)),
              int(round(beta[3] * SCALE)), int(round(beta[4] * SCALE))]
        HI = int(np.ceil(hi * SCALE)) if np.isfinite(hi) else (1 << 31) - 1
        LO = int(np.floor(lo * SCALE)) if np.isfinite(lo) else -(1 << 31)
        ints.append((wi, bi, LO, HI))
        if lr:
            Zi = np.array([bi + wi[0] * r[1] + wi[1] * r[2] + wi[2] * r[3] + wi[3] * r[4] for r in lr], np.int64)
            v = np.where(Zi >= HI, 0, np.where(Zi <= LO, 1, 2))
            lab = np.array([r[5] for r in lr])
            decided = v != 2
            agree = (v[decided] == lab[decided]).mean() if decided.any() else float("nan")
            rep.append(f"{m:>2} {lane['name']:18} {len(lr):>6} {(v == 0).mean():>8.1%} {(v == 1).mean():>6.1%} "
                       f"{(v == 2).mean():>6.1%} {agree:>7.2%} {(v == lab).mean():>9.2%}")
        else:
            rep.append(f"{m:>2} {lane['name']:18} {0:>6}  (no rows: always escalates)")
    rep.append("agree* = agreement with the LLM on the calls the lane decided itself (excludes escalations)")

    S = np.arange(1 << 18, dtype=np.int64)
    t, r, nu, un = (S >> 10) & 255, (S >> 2) & 255, (S >> 1) & 1, S & 1
    word = np.zeros(1 << 18, dtype=np.uint64)
    for m, (wi, bi, LO, HI) in enumerate(ints):
        Z = bi + wi[0] * t + wi[1] * r + wi[2] * nu + wi[3] * un
        v = np.where(Z >= HI, 0, np.where(Z <= LO, 1, 2)).astype(np.uint64)
        word |= v << np.uint64(2 * m)
    word.astype("<u8").tofile(f"{a.out}/lanes.bin")

    with open(f"{a.out}/lanes.h", "w") as h:
        h.write("// generated by build_lanes.py: fixed-point lanes, z = B + WT*trust + WR*risk + WN*nu + WU*un\n")
        h.write("#ifndef CORETEX_LANES_GEN_H\n#define CORETEX_LANES_GEN_H\n")
        h.write("#define NLANES 32\n")
        h.write(f'#define LANES_SPEC_SHA256 "{spec_sha}"\n')
        h.write(f"#define LANE_EMPTY_MASK 0x{sum(1 << m for m, _ in empty):08x}u  /* bit m set = slot m is empty */\n")
        for nm, col in [("WT", lambda q: q[0][0]), ("WR", lambda q: q[0][1]), ("WN", lambda q: q[0][2]),
                        ("WU", lambda q: q[0][3]), ("B", lambda q: q[1]), ("LO", lambda q: q[2]), ("HI", lambda q: q[3])]:
            h.write(f"static const long long {nm}[NLANES] = {{{', '.join(str(col(q)) for q in ints)}}};\n")
        h.write("static const char *LANE_NAME[NLANES] = {" + ", ".join(f'"{l["name"]}"' for l in lanes) + "};\n")
        h.write("#endif\n")
    tools = sorted({t for l in lanes for t in l["tools"]})
    with open(f"{a.out}/tools.h", "w") as h:
        h.write("#ifndef CORETEX_TOOLS_GEN_H\n#define CORETEX_TOOLS_GEN_H\n")
        h.write(f"#define NTOOLS {len(tools)}\n")
        h.write("static const char *TOOL_NAME[NTOOLS] = {" + ", ".join(f'"{t}"' for t in tools) + "};\n")
        masks = []
        for tl in tools:
            mk = 0
            for m, l in enumerate(lanes):
                if tl in l["tools"]:
                    mk |= 3 << (2 * m)
            masks.append(mk)
        h.write("static const unsigned long long TOOL_MASK[NTOOLS] = {" + ", ".join(f"0x{mk:016x}ull" for mk in masks) + "};\n")
        h.write("#endif\n")
    open(f"{a.out}/report.txt", "w").write("\n".join(rep) + "\n")
    print("\n".join(rep))
    print(f"wrote {a.out}/lanes.h, {a.out}/tools.h, {a.out}/lanes.bin ({word.nbytes:,} bytes)")


if __name__ == "__main__":
    main()
