#!/usr/bin/env python3
"""Exhaustive checker for the CORETEX 16-bit decision kernel.

State s in [0, 65536):  t = s & 127,  r = (s >> 7) & 127,  blk = s >> 14.

Float spec   (NUMBERS.md section 1):  z = -0.9 + 4.0*(t/127) - 3.2*(r/127)
             approve iff z > 0 and blk == 0.
Integer form (NUMBERS.md section 1):  Z = 1270*z = -1143 + 40*t - 32*r
             approve iff Z > 0 and blk == 0.

Every property is checked over the full domain of 65,536 states. Spec
comparisons use exact rational arithmetic (fractions.Fraction). Float checks
are labelled. A mutant battery re-runs the properties on deliberately broken
kernels to show that the checker reports exact failing states.

Usage:
    python3 formal_check.py            # real kernel P1..P7, then mutant battery

Exit status: 0 if every real-kernel property holds, 1 otherwise.
Mutant results are informational: each mutant must be CAUGHT (some property
fails) unless it is a true equivalent mutant, which must NOT be caught.
"""
import itertools
import sys
from fractions import Fraction as Fr

import numpy as np

NSTATES = 1 << 16
REAL = dict(name="real", const=-1143, rcoef=-32, flagmask=3, ge0=False)

MUTANTS = [
    dict(name="M1_threshold_one_step_low", const=-1103, rcoef=-32, flagmask=3, ge0=False,
         what="constant -1143 -> -1103 (boundary moves one t-step earlier)",
         expect="CAUGHT"),
    dict(name="M2_threshold_one_step_high", const=-1183, rcoef=-32, flagmask=3, ge0=False,
         what="constant -1143 -> -1183 (boundary moves one t-step later)",
         expect="CAUGHT"),
    dict(name="M3_ge_zero_equivalent", const=-1143, rcoef=-32, flagmask=3, ge0=True,
         what="Z > 0 -> Z >= 0 (true equivalent mutant: Z is odd, never 0)",
         expect="NOT CAUGHT"),
    dict(name="M4_flag_bit14_only", const=-1143, rcoef=-32, flagmask=1, ge0=False,
         what="flag test checks only bit 14, ignores bit 15",
         expect="CAUGHT"),
    dict(name="M5_r_slope_31", const=-1143, rcoef=-31, flagmask=3, ge0=False,
         what="r coefficient -32 -> -31",
         expect="CAUGHT"),
]

# ---------------------------------------------------------------- definitions

def fields(s):
    return s & 127, (s >> 7) & 127, s >> 14


def state(t, r, blk=0):
    return t | (r << 7) | (blk << 14)


def Zof(t, r, p):
    return p["const"] + 40 * t + p["rcoef"] * r


def dec(s, p):
    t, r, blk = fields(s)
    Z = Zof(t, r, p)
    ok = (Z >= 0) if p["ge0"] else (Z > 0)
    return 1 if (ok and (blk & p["flagmask"]) == 0) else 0


# Exact spec, precomputed per (t, r). ZEXACT = 1270 * z as a Fraction.
ZEXACT = {}
for _t in range(128):
    for _r in range(128):
        ZEXACT[(_t, _r)] = 1270 * (Fr(-9, 10) + Fr(4) * Fr(_t, 127) - Fr(16, 5) * Fr(_r, 127))


def spec_dec(s):
    t, r, blk = fields(s)
    return 1 if (ZEXACT[(t, r)] > 0 and blk == 0) else 0


# Reference boundary table from the exact spec: T[r] = least t with approve, else 128.
TSPEC = []
for _r in range(128):
    _T = 128
    for _t in range(128):
        if ZEXACT[(_t, _r)] > 0:
            _T = _t
            break
    TSPEC.append(_T)


def desc(s, p=REAL):
    t, r, blk = fields(s)
    return f"s={s} (t={t}, r={r}, blk={blk}) Z={Zof(t, r, p)} got_dec={dec(s, p)} spec_dec={spec_dec(s)}"


def result(pid, title, checked, fails, note=""):
    return dict(id=pid, title=title, checked=checked, nfail=len(fails), fails=fails, note=note)


# ---------------------------------------------------------------- properties

def p1a_arith(p):
    """Integer Z equals 1270*z exactly, and has the same sign, for all 65,536 states."""
    fails = []
    for s in range(NSTATES):
        t, r, _ = fields(s)
        Z = Zof(t, r, p)
        ze = ZEXACT[(t, r)]
        if Z != ze or (Z > 0) != (ze > 0):
            fails.append(f"s={s} (t={t}, r={r}) Z={Z} 1270z={ze}")
    return result("P1a", "integer Z == 1270*z exactly, same sign (all 65,536 states)", NSTATES, fails)


def p1b_decision(p):
    """Kernel decision equals the exact float-spec decision on all 65,536 states."""
    fails = [desc(s, p) for s in range(NSTATES) if dec(s, p) != spec_dec(s)]
    return result("P1b", "kernel decision == float spec (z>0 and blk==0), all 65,536", NSTATES, fails)


def p1c_float_sign():
    """Double-precision evaluation of the float spec agrees in sign with the exact value
    on all 16,384 (t,r) pairs, and the smallest |z| is well above rounding error."""
    fails = []
    min_abs = None
    for t in range(128):
        for r in range(128):
            zf = -0.9 + 4.0 * (t / 127) - 3.2 * (r / 127)
            ze = ZEXACT[(t, r)] / 1270
            if (zf > 0) != (ze > 0):
                fails.append(f"t={t} r={r} zf={zf!r} exact={float(ze)!r}")
            a = abs(zf)
            if min_abs is None or a < min_abs:
                min_abs = a
    res = result("P1c", "float64 spec sign == exact sign on all 16,384 (t,r) pairs", 128 * 128, fails,
                 note=f"min |z_float| = {min_abs!r} (exact min |z| = 1/1270 = {1/1270!r})")
    return res


def p2_mono_t(p):
    """Approval is monotone non-decreasing in t: approve(t,r) => approve(t+1,r)."""
    fails = []
    checked = 0
    for blk in range(4):
        for r in range(128):
            for t in range(127):
                checked += 1
                if dec(state(t, r, blk), p) == 1 and dec(state(t + 1, r, blk), p) == 0:
                    fails.append(f"t={t}->{t+1} r={r} blk={blk}")
    return result("P2", "monotone non-decreasing in t (approve(t,r) => approve(t+1,r))", checked, fails)


def p3_mono_r(p):
    """Approval is monotone non-increasing in r: approve(t,r) => approve(t,r-1)."""
    fails = []
    checked = 0
    for blk in range(4):
        for r in range(1, 128):
            for t in range(128):
                checked += 1
                if dec(state(t, r, blk), p) == 1 and dec(state(t, r - 1, blk), p) == 0:
                    fails.append(f"r={r}->{r-1} t={t} blk={blk}")
    return result("P3", "monotone non-increasing in r (approve(t,r) => approve(t,r-1))", checked, fails)


def p4_flags(p):
    """Any flag bit set => deny, for all (t,r) and all blk in {1,2,3}."""
    fails = []
    checked = 0
    nontrivial = 0  # flagged states where the arithmetic alone would approve
    for blk in (1, 2, 3):
        for r in range(128):
            for t in range(128):
                checked += 1
                if Zof(t, r, p) > 0:
                    nontrivial += 1
                if dec(state(t, r, blk), p) != 0:
                    fails.append(f"t={t} r={r} blk={blk}")
    return result("P4", "any flag set => deny (blk in {1,2,3})", checked, fails,
                  note=f"non-trivial: {nontrivial} flagged states have Z>0 and would approve without the flag test")


def p5_table_and_reduced(p):
    """(a) decision == (t >= T[r]) for blk=0, with T from the exact spec.
    (b) decision == (5t - 4r >= 143) for blk=0 (reduced form, threshold/8)."""
    fails = []
    checked = 0
    for r in range(128):
        for t in range(128):
            checked += 1
            s = state(t, r, 0)
            d = dec(s, p)
            if d != (1 if t >= TSPEC[r] else 0):
                fails.append(f"table: t={t} r={r} T[r]={TSPEC[r]} got_dec={d}")
            if d != (1 if 5 * t - 4 * r >= 143 else 0):
                fails.append(f"reduced: t={t} r={r} 5t-4r={5*t-4*r} got_dec={d}")
    return result("P5", "decision == threshold table T[r] and == (5t-4r >= 143), blk=0", checked, fails)


def p6_count(p):
    """Count approvals over all 65,536 states, by brute force and from the table."""
    brute = sum(dec(s, p) for s in range(NSTATES))
    from_table = sum(128 - T for T in TSPEC if T < 128)
    spec_count = sum(spec_dec(s) for s in range(NSTATES))
    fails = []
    if brute != spec_count:
        fails.append(f"brute count {brute} != spec count {spec_count}")
    if from_table != spec_count:
        fails.append(f"table count {from_table} != spec count {spec_count}")
    return result("P6", "approval count (brute force vs table) over all 65,536 states", NSTATES, fails,
                  note=f"approvals = {brute} (table-derived {from_table}, spec {spec_count}); "
                       f"blk=0 states = 16384")


def p7_robustness():
    """Robustness of the spec decision to coefficient perturbation.

    Coefficients (c, a, b) = (-0.9, 4.0, -3.2). Perturbation (dc, da, db) with each
    |component| <= eps. Over blk=0 states, z' = z + dc + da*x + db*y with x=t/127, y=r/127
    in [0,1]. The worst case for an approved state is -eps*(1+x+y), for a denied state
    +eps*(1+x+y). Therefore no decision flips iff eps < |z|/(1+x+y) for every blk=0 state,
    and the supremum over states is eps* = min |z|/(1+x+y) = min |Z|/(10*(127+t+r)).
    The minimum is computed exactly, and the bisection below re-checks it with floats
    over the 8 box vertices (z' is affine in the perturbation, so vertices are the worst case).
    """
    out = {}
    # min |Z| over all states (Z does not depend on blk)
    minZ = min(abs(Zof(t, r, REAL)) for t in range(128) for r in range(128))
    minZ_at = [(t, r) for t in range(128) for r in range(128) if abs(Zof(t, r, REAL)) == minZ]
    out["minZ"] = minZ
    out["minZ_at"] = minZ_at

    best = None
    argmins = []
    mismatch = 0
    for s in range(NSTATES):
        t, r, blk = fields(s)
        if blk != 0:
            continue
        z = ZEXACT[(t, r)] / 1270
        m = abs(z) / (1 + Fr(t, 127) + Fr(r, 127))
        m_closed = Fr(abs(Zof(t, r, REAL)), 10 * (127 + t + r))
        if m != m_closed:
            mismatch += 1
        if best is None or m < best:
            best = m
            argmins = [(t, r)]
        elif m == best:
            argmins.append((t, r))
    out["eps_exact"] = best
    out["argmins"] = argmins
    out["closed_form_mismatch"] = mismatch

    # float bisection with exhaustive vertex re-check over the 16,384 blk=0 states
    T_arr = np.array([t for r in range(128) for t in range(128)], dtype=np.float64)
    R_arr = np.array([r for r in range(128) for t in range(128)], dtype=np.float64)
    X = T_arr / 127.0
    Y = R_arr / 127.0
    C, A, B = -0.9, 4.0, -3.2
    base = ((C + A * X) + B * Y) > 0.0
    exact_base = np.array([ZEXACT[(int(t), int(r))] > 0 for t, r in zip(T_arr, R_arr)])
    out["float_base_vs_exact_mismatch"] = int(np.sum(base != exact_base))

    def witness(eps):
        for dc, da, db in itertools.product((-1.0, 1.0), repeat=3):
            z = ((C + dc * eps) + (A + da * eps) * X) + (B + db * eps) * Y
            bad = np.flatnonzero((z > 0.0) != base)
            if bad.size:
                i = int(bad[0])
                return dict(vertex=(dc, da, db), t=int(T_arr[i]), r=int(R_arr[i]), n_bad=int(bad.size))
        return None

    lo, hi = 0.0, 1e-2
    assert witness(hi) is not None, "upper bracket must fail"
    for _ in range(200):
        mid = (lo + hi) / 2
        if witness(mid) is None:
            lo = mid
        else:
            hi = mid
    out["eps_bisect"] = lo
    out["witness_just_above"] = witness(float(best) * (1 + 1e-6))
    out["pass_just_below"] = witness(float(best) * (1 - 1e-6)) is None

    # random interior perturbations at 0.999*eps* must all keep decisions (sanity of vertex claim)
    rng = np.random.default_rng(12345)
    eps0 = float(best) * 0.999
    flips = 0
    for _ in range(2000):
        d = rng.uniform(-eps0, eps0, size=3)
        z = ((C + d[0]) + (A + d[1]) * X) + (B + d[2]) * Y
        flips += int(np.sum((z > 0.0) != base))
    out["random_flips_at_0p999"] = flips
    return out


# ---------------------------------------------------------------- runners

def run_all(p):
    return [p1a_arith(p), p1b_decision(p), p2_mono_t(p), p3_mono_r(p),
            p4_flags(p), p5_table_and_reduced(p), p6_count(p)]


def show_result(r, nexample=8):
    status = "PASS" if r["nfail"] == 0 else "FAIL"
    print(f"[{status}] {r['id']}  {r['title']}")
    print(f"       checked={r['checked']}  failures={r['nfail']}")
    if r["note"]:
        print(f"       note: {r['note']}")
    for f in r["fails"][:nexample]:
        print(f"       - {f}")
    if r["nfail"] > nexample:
        print(f"       ... {r['nfail'] - nexample} more")


def print_table():
    print("       T[r] (least t approved, blk=0; 128 = never approved):")
    for start in range(0, 128, 16):
        row = " ".join(f"{r:3d}:{TSPEC[r]:3d}" for r in range(start, start + 16))
        print("         " + row)


def main():
    print("=" * 78)
    print("CORETEX decision kernel: exhaustive formal check over all 65,536 states")
    print("spec : z = -0.9 + 4.0*(t/127) - 3.2*(r/127), approve iff z>0 and blk==0")
    print("impl : Z = -1143 + 40t - 32r,                 approve iff Z>0 and blk==0")
    print("=" * 78)

    real_results = [p1a_arith(REAL), p1b_decision(REAL), p1c_float_sign()]
    real_results += [p2_mono_t(REAL), p3_mono_r(REAL), p4_flags(REAL),
                     p5_table_and_reduced(REAL), p6_count(REAL)]
    print("\n--- REAL KERNEL: properties P1..P6 ---")
    for r in real_results:
        show_result(r)
        if r["id"] == "P6":
            print_table()
    all_pass = all(r["nfail"] == 0 for r in real_results)

    print("\n--- P7: robustness margin (float-spec coefficients) ---")
    q = p7_robustness()
    print(f"[{'PASS' if q['closed_form_mismatch'] == 0 else 'FAIL'}] P7a  min |Z| over all states = {q['minZ']}")
    print(f"       states achieving min |Z|: {q['minZ_at'][:6]}{' ...' if len(q['minZ_at']) > 6 else ''}"
          f" (count {len(q['minZ_at'])})")
    print(f"       float z at min |Z|: |z| = 1/1270 = {1/1270:.6e}; approximately 7.87e-4")
    p7a_ok = q["closed_form_mismatch"] == 0 and q["minZ"] == 1
    print(f"[{'PASS' if q['float_base_vs_exact_mismatch'] == 0 else 'FAIL'}] P7b  float base decision == exact on 16,384 blk=0 pairs,"
          f" mismatches = {q['float_base_vs_exact_mismatch']}")
    print(f"[{'PASS' if p7a_ok else 'FAIL'}] P7c  closed form |Z|/(10(127+t+r)) == |z|/(1+x+y) on all blk=0 states,"
          f" mismatches = {q['closed_form_mismatch']}")
    eps = q["eps_exact"]
    print(f"       exact eps* = min |z|/(1+x+y) over blk=0 states = {eps} = {float(eps):.12e}")
    print(f"       attained at (t,r) = {q['argmins']}  (state s = t | r<<7)")
    print(f"       bisection (float, vertex check, 200 iters) eps = {q['eps_bisect']:.12e}")
    agree = abs(q["eps_bisect"] - float(eps)) <= 1e-9 * float(eps)
    print(f"[{'PASS' if agree else 'FAIL'}] P7d  bisection agrees with exact eps* to relative 1e-9:"
          f" |diff| = {abs(q['eps_bisect'] - float(eps)):.3e}")
    print(f"[{'PASS' if q['pass_just_below'] else 'FAIL'}] P7e  exhaustive vertex check passes at 0.999999*eps*")
    wa = q["witness_just_above"]
    if wa:
        wt, wr = wa["t"], wa["r"]
        print(f"       witness at 1.000001*eps*: state s={state(wt, wr)} (t={wt}, r={wr}), "
              f"perturbation vertex (dc,da,db)={wa['vertex']}, flipped states at this eps={wa['n_bad']}")
        print(f"       exact z there = {float(ZEXACT[(wt, wr)] / 1270):.6e}, Z = {Zof(wt, wr, REAL)}")
    print(f"       random interior perturbations at 0.999*eps*: flips = {q['random_flips_at_0p999']} (of 2000 draws x 16384 states)")
    p7_pass = p7a_ok and q["float_base_vs_exact_mismatch"] == 0 and agree and q["pass_just_below"] \
        and q["random_flips_at_0p999"] == 0 and wa is not None
    all_pass = all_pass and p7_pass

    print("\n--- MUTANT BATTERY (the checker must catch broken kernels) ---")
    for m in MUTANTS:
        print(f"\nMUTANT {m['name']}: {m['what']}   expected: {m['expect']}")
        res = run_all(m)
        failed = [r for r in res if r["nfail"] > 0]
        verdict = "CAUGHT" if failed else "NOT CAUGHT"
        ok = (verdict == m["expect"])
        for r in res:
            show_result(r, nexample=4)
        print(f"  verdict: {verdict} (failing properties: {[r['id'] for r in failed]}) -> "
              f"{'as expected' if ok else 'UNEXPECTED'}")
        if not ok:
            all_pass = False

    print("\n" + "=" * 78)
    print("REAL KERNEL RESULT: " + ("ALL PROPERTIES HOLD" if all_pass else "SOMETHING FAILED"))
    print("=" * 78)
    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(main())
