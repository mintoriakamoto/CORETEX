"""Classify a workload -> what optimisation is actually available.
Built from the measured price list; validated against every case measured today.
"""
L1_TABLE = 64*1024        # 64 KiB - table must fit
L2_SET   = 24*1024*1024   # 24 MiB - input must fit
REG_FILE = 5*1024*1024    # 5.00 MiB total registers on this card

def classify(working_set_bytes, reducible, spills_to_local, per_round_access, n_kernels=1):
    """Return (class, available_speedup, the single thing to do)."""
    ws = working_set_bytes
    # 1. spilled state touched every round -> placement win, size unchanged
    if spills_to_local and per_round_access and ws <= REG_FILE:
        return ("SPILLED_TINY", 14.98, "named scalars / full unroll (size unchanged)")
    # 2. already fits L1
    if ws <= L1_TABLE:
        if spills_to_local:
            return ("FITS_BUT_SPILLED", 14.98, "named scalars")
        return ("FITS_L1", 1.01, "nothing - already at the floor")
    # 3. fits L2
    if ws <= L2_SET:
        if reducible:
            return ("REDUCIBLE_TO_L1", 6.05, "shrink to <64 KiB (this changes the problem)")
        return ("FITS_L2", 1.01, "nothing - L2 is already the level")
    # 4. over L2
    if reducible:
        return ("REDUCIBLE_TO_L2", 2.48, "shrink to <24 MiB (this changes the problem)")
    # order matters: a set far over L2 cannot be fused into it. Fusion only helps when the
    # *intermediate* is near L2, not when the whole working set is far beyond it.
    # a multi-kernel chain over a near-L2 intermediate is a FUSION problem (5.7x),
    # which beats what persistence can give (1.23x). Check fusion first.
    if ws <= L2_SET*4 and n_kernels > 1:
        return ("BOUNDARY_BOUND", 5.7, "fuse so the intermediate stays in L2")
    if ws <= L2_SET*1.5:
        return ("JUST_OVER_L2", 1.23, "L2 persistence, hitRatio ~0.5, no code change")
    return ("IRREDUCIBLE_OVER_L2", 1.01, "nothing - at the DRAM wall")

# ---- validate against every case measured today ----
cases = [
  ("keccak-f1600",              200,        False, True,  True,  1, 14.20),
  ("Threefish-512",              64,        False, True,  True,  1, 16.04),
  ("decision LUT, irreducible",  256*1024,  False, False, False, 1, 1.01),
  ("phi-2 decode (weights)",     1782*1024*1024, False, False, False, 40, 1.26),
  ("2 KiB table, no spill",      2*1024,    False, False, False, 1, 1.01),
  ("Strata prefill chain",       32*1024*1024, False, False, False, 32, 5.70),
  ("32 MiB set + L2 persist",    32*1024*1024, False, False, False, 1, 1.23),
  ("Strata decode kernel",       4096,      False, False, False, 40, 1.00),
]
print(f"{'workload':<28} {'class':<22} {'pred':>7} {'meas':>7} {'err':>8}")
print("-"*78)
ok=0
for name, ws, red, spill, per, nk, meas in cases:
    cls, pred, act = classify(ws, red, spill, per, nk)
    err = (pred-meas)/meas*100
    good = abs(err) < 25
    ok += good
    print(f"{name:<28} {cls:<22} {pred:>6.2f}x {meas:>6.2f}x {err:>+7.0f}% {'ok' if good else 'MISS'}")
print("-"*78)
print(f"{ok}/{len(cases)} within 25%")
print("\n--- decision procedure ---")
print("1. is the state spilled to local memory AND touched per round?  -> 14.98x")
print("2. does the working set fit L1 (64 KiB)?                        -> 1.01x, stop")
print("3. does it fit L2 (24 MiB)?                                     -> 1.01x, stop")
print("4. is it reducible?            -> the cliff price, but you changed the problem")
print("5. just over L2 and fixed?     -> 1.23x via L2 persistence")
print("6. multi-kernel and over L2?   -> 5.7x via fusion")
print("7. none of the above           -> 1.01x, at the DRAM wall, stop")
