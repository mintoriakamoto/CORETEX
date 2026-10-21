# Copyright (c) 2026 Jonathan Cook. Regression gate: STE must not be worse than soft on any task, seed, or area.
import json, statistics as st
rows = [json.loads(l) for l in open("/home/user/CORETEX/demo/bench_fix/results.jsonl")]
ok_all = True
for task in ["digits", "cancer", "adult"]:
    S = {r["seed"]: r for r in rows if r["task"] == task and r["method"] == "soft"}
    T = {r["seed"]: r for r in rows if r["task"] == task and r["method"] == "ste"}
    seeds = sorted(set(S) & set(T))
    if not seeds: print(task, "no paired results"); ok_all = False; continue
    s_acc = [S[k]["compiled_acc"] for k in seeds]; t_acc = [T[k]["compiled_acc"] for k in seeds]
    per_seed_ok = all(t >= s for s, t in zip(s_acc, t_acc))
    exact_ok = all(T[k]["mismatches"] == 0 and S[k]["mismatches"] == 0 for k in seeds)
    mem_ok = all(T[k]["table_bytes"] == S[k]["table_bytes"] for k in seeds)
    print(f"{task:7s} seeds={len(seeds)}  soft {st.mean(s_acc)*100:5.2f}±{st.stdev(s_acc)*100 if len(seeds)>1 else 0:4.2f}  "
          f"ste {st.mean(t_acc)*100:5.2f}±{st.stdev(t_acc)*100 if len(seeds)>1 else 0:4.2f}  "
          f"per-seed no-regression={per_seed_ok}  exact={exact_ok}  memory-unchanged={mem_ok}  "
          f"majority={S[seeds[0]]['majority']*100:.1f}  logistic={st.mean([S[k]['logistic_acc'] for k in seeds])*100:.1f}  mlp={st.mean([S[k]['mlp64_acc'] for k in seeds])*100:.1f}")
    ok_all &= per_seed_ok and exact_ok and mem_ok
print("GATE:", "PASS (no regression in any area)" if ok_all else "FAIL (regression present)")
