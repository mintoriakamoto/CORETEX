# Copyright (c) 2026 Jonathan Cook. Figures from saved result files only; no numbers are typed in here.
import json, glob, statistics as st
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
R = "/home/user/CORETEX/demo"
OUT = f"{R}/viz"

def load(pattern):
    return [json.load(open(p)) for p in sorted(glob.glob(pattern))]

# 1. LUT network vs MLP on digits (3 seeds) and any real-task runs
digits = load(f"{R}/lutnet/results_seed*.json")
adult = load(f"{R}/realtask/adult_seed*.json")
cifar = load(f"{R}/lutnet/cifar_seed*.json")

rows = []
if digits:
    rows.append(("digits\n(3 seeds)", [d["compiled_hard_acc"] for d in digits], [d["mlp_64_acc"] for d in digits]))
if adult:
    rows.append(("Adult income\n(%d seeds)" % len(adult), [a["compiled_lut_acc"] for a in adult], [a["mlp64_acc"] for a in adult]))
if cifar:
    rows.append(("CIFAR-10\n(%d seeds)" % len(cifar), [c["compiled_lut_acc"] for c in cifar], [c["mlp_acc"] for c in cifar]))

fig, ax = plt.subplots(figsize=(8, 4.5))
w = 0.38
for i, (name, lut, mlp) in enumerate(rows):
    for j, (vals, label, col) in enumerate([(lut, "compiled LUT net", "#2b6cb0"), (mlp, "MLP baseline", "#a0aec0")]):
        m = st.mean(vals); sd = st.stdev(vals) if len(vals) > 1 else 0
        ax.bar(i + (j - 0.5) * w, m, w, yerr=sd, color=col, capsize=4, label=label if i == 0 else None)
        ax.text(i + (j - 0.5) * w, m + 0.015, f"{m*100:.1f}%", ha="center", fontsize=8)
ax.set_xticks(range(len(rows))); ax.set_xticklabels([r[0] for r in rows])
ax.set_ylabel("test accuracy"); ax.set_ylim(0.5, 1.0)
ax.set_title("Compiled LUT network vs MLP (mean ± sd over seeds)")
ax.legend(loc="lower right"); fig.tight_layout(); fig.savefig(f"{OUT}/accuracy_vs_mlp.png", dpi=150)

# 2. Memory: LUT table bytes vs float MLP parameter bytes, where both are recorded
mem = []
for d in digits[:1]:
    mem.append(("digits", d["lut_table_bytes"], d["mlp_params"] * 4))
for a in adult[:1]:
    mem.append(("Adult", a["lut_table_bytes"], a["mlp_params"] * 4))
if mem:
    fig, ax = plt.subplots(figsize=(7, 4))
    xs = range(len(mem))
    ax.bar([x - 0.2 for x in xs], [m[1] / 1024 for m in mem], 0.4, label="LUT tables (bits, packed)", color="#2b6cb0")
    ax.bar([x + 0.2 for x in xs], [m[2] / 1024 for m in mem], 0.4, label="MLP float32 weights", color="#a0aec0")
    ax.set_xticks(list(xs)); ax.set_xticklabels([m[0] for m in mem]); ax.set_ylabel("KiB")
    ax.set_title("Model size at inference"); ax.legend(); fig.tight_layout(); fig.savefig(f"{OUT}/memory.png", dpi=150)

# 3. Cascade trade-off (escalation fraction vs combined accuracy)
try:
    c = json.load(open(f"{R}/cascade/results.json"))
    sw = c["sweep"]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot([s["escalated_frac"] for s in sw], [s["combined_acc"] for s in sw], "o-", color="#2b6cb0", label="cheap tier + gate")
    ax.axhline(c["expensive_standin_acc"], ls="--", color="#718096", label="expensive tier alone (stand-in)")
    ax.axhline(c["cheap_only_acc"], ls=":", color="#e53e3e", label="cheap tier alone")
    for s in sw:
        ax.annotate(f"τ={s['tau']}", (s["escalated_frac"], s["combined_acc"]), textcoords="offset points", xytext=(4, 4), fontsize=8)
    ax.set_xlabel("fraction sent to expensive tier"); ax.set_ylabel("combined accuracy")
    ax.set_title("Cascade gate on breast cancer (single split, stand-in tier)")
    ax.legend(fontsize=8); fig.tight_layout(); fig.savefig(f"{OUT}/cascade_tradeoff.png", dpi=150)
except FileNotFoundError:
    pass

# 4. One LUT neuron: K=4 input bits index a 16-entry table, output is one bit
import numpy as np
fig, ax = plt.subplots(figsize=(7, 3.2)); ax.axis("off")
ax.text(0.02, 0.85, "one LUT neuron:  4 input bits  →  index 0..15  →  table entry  →  1 output bit", fontsize=10)
for k in range(4):
    ax.add_patch(plt.Rectangle((0.02 + k * 0.1, 0.35), 0.07, 0.25, fill=False))
    ax.text(0.055 + k * 0.1, 0.47, f"b{k}", ha="center", fontsize=10)
    ax.annotate("", xy=(0.45, 0.45), xytext=(0.02 + k * 0.1 + 0.07, 0.47), arrowprops=dict(arrowstyle="->", lw=0.6))
ax.add_patch(plt.Rectangle((0.45, 0.2), 0.12, 0.5, fill=False))
ax.text(0.51, 0.45, "table\n16 bits", ha="center", fontsize=9)
ax.annotate("", xy=(0.75, 0.45), xytext=(0.57, 0.45), arrowprops=dict(arrowstyle="->"))
ax.text(0.8, 0.45, "out bit", fontsize=10)
fig.savefig(f"{OUT}/lut_neuron.png", dpi=150, bbox_inches="tight")
print("figures written to", OUT)
