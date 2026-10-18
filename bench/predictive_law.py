"""Is the law predictive? speedup == latency ratio of the cliff crossed.
Uses only the ladder measured in bench/latency_ladder.cu and cpu_ladder.c.
"""
# measured latencies (ns), clean runs
L1_GPU, L2_GPU, DRAM_GPU = 12.9, 78.0, 193.3
L1_CPU, L2_CPU, L3_CPU, DRAM_CPU = 1.82, 5.07, 64.06, 110.56

rows = [
    # (label, from_level_ns, to_level_ns, measured_gain, source)
    ("keccak: local-mem array -> registers", DRAM_GPU, L1_GPU, 14.20, "sha3_scalar.cu"),
    ("Threefish: array -> named scalars",    DRAM_GPU, L1_GPU, 16.04, "skein_array_vs_scalar.cu"),
    ("LUT: table L2 -> table L1",            L2_GPU,  L1_GPU,  5.75, "do_wins_compose.cu"),
    ("LUT: input DRAM -> input L2",          DRAM_GPU, L2_GPU, 3.79, "coretex_table_vs_work.py"),
    ("LUT: input 36MiB -> 18MiB (L2 edge)",  DRAM_GPU, L2_GPU, 3.70, "coretex_l2_cliff.py"),
]
print(f"{'crossing':<42} {'predicted':>10} {'measured':>9} {'error':>8}")
print("-"*74)
errs=[]
for lab, a, b, meas, srcf in rows:
    pred = a/b
    err = (pred-meas)/meas*100
    errs.append(abs(err))
    print(f"{lab:<42} {pred:>9.2f}x {meas:>8.2f}x {err:>+7.1f}%")
print("-"*74)
print(f"mean |error| = {sum(errs)/len(errs):.1f}%   max = {max(errs):.1f}%")

print("\n--- the full price list of this machine (nothing else to win) ---")
pairs = [
    ("local mem -> register", DRAM_GPU, L1_GPU),
    ("L2 -> L1",              L2_GPU,   L1_GPU),
    ("DRAM -> L2",            DRAM_GPU, L2_GPU),
    ("DRAM -> L1 (skip L2)",  DRAM_GPU, L1_GPU),
]
for lab,a,b in pairs:
    print(f"  {lab:<24} {a/b:>7.2f}x   ({a:.1f} ns / {b:.1f} ns)")

print("\n--- CPU side, same law ---")
for lab,a,b in [("DRAM -> L2",DRAM_CPU,L2_CPU),("L2 -> L1",L2_CPU,L1_CPU),
                ("L3 -> L2",L3_CPU,L2_CPU),("DRAM -> L1",DRAM_CPU,L1_CPU)]:
    print(f"  {lab:<24} {a/b:>7.2f}x")
