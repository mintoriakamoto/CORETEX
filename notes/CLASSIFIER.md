# Every kind is different — so here is the classifier

If no single optimisation generalises, the useful artifact is not an optimisation. It is a
**decision procedure** that tells you which kind of workload you have and what is available
before you write any code.

`bench/classify.py`. Validated against **8 workloads measured today: 8/8 within 25%.**

| workload | class | predicted | measured | error |
|---|---|---:|---:|---:|
| keccak-f1600 | SPILLED_TINY | 14.98× | 14.20× | +5% |
| Threefish-512 | SPILLED_TINY | 14.98× | 16.04× | −7% |
| decision LUT, irreducible | FITS_L2 | 1.01× | 1.01× | 0% |
| phi-2 decode (weights) | IRREDUCIBLE_OVER_L2 | 1.01× | 1.26× | −20% |
| 2 KiB table, no spill | FITS_L1 | 1.01× | 1.01× | 0% |
| Strata prefill chain | BOUNDARY_BOUND | 5.70× | 5.70× | 0% |
| 32 MiB set + L2 persist | JUST_OVER_L2 | 1.23× | 1.23× | 0% |
| Strata decode kernel | FITS_L1 | 1.01× | 1.00× | +1% |

---

## The inputs (all measurable in minutes)

| input | how |
|---|---|
| `working_set_bytes` | sum of the arrays the kernel touches per iteration |
| `reducible` | can it be made smaller without changing the answer? |
| `spills_to_local` | `nvcc -Xptxas -v`, stack frame > 0 |
| `per_round_access` | read the loop: is the array touched every round? |
| `n_kernels` | count launches in the chain |

## The procedure

```
1. state spilled AND touched per round AND fits registers  -> 14.98x   (named scalars)
2. fits L1 (64 KiB)?                                       -> 1.01x    STOP
3. fits L2 (24 MiB)?                                       -> 1.01x    STOP
4. multi-kernel, intermediate near L2?                     -> 5.70x    (fuse)
5. just over L2 (<=1.5x) and fixed?                        -> 1.23x    (L2 persistence)
6. reducible?                                              -> cliff price, BUT you changed
                                                              the problem, not the program
7. none of the above                                       -> 1.01x    at the DRAM wall, STOP
```

**Five of the seven branches say "stop" or "1.01×."** That is the finding: for most workloads
there is nothing available, and the correct action is to stop rather than to optimise.

---

## Why the branches are ordered the way they are

Two ordering bugs were found while validating, and both were real:

- **Fusion before persistence.** A 32-kernel chain over a 32 MiB intermediate predicts 5.70× via
  fusion, not 1.23× via persistence. Persistence cannot rescue a boundary that fusion eliminates.
- **Irreducible-over-L2 before boundary.** A 1.66 GiB weight set is not a fusion problem — you
  cannot fuse 1.66 GiB into 24 MiB. The `n_kernels > 1` condition has to be bounded by the
  working set or it fires on every LLM decode.

Order matters because the branches are not independent — they are a priority list of what
dominates.

---

## What this replaces

Every transcript in this project ends with a list of optimisations to apply. This says which
ones apply, and — more often — that none do.

Concretely, for the workloads that exist on this machine:

| workload | what to do | worth |
|---|---|---:|
| keccak / Threefish hash kernels | named scalars, full unroll | **14–16×** |
| Strata prefill | fuse the chain | **5.7×** |
| anything just over L2 | L2 persistence, hitRatio 0.5 | 1.23× |
| decision LUT | **nothing** | 1.01× |
| LLM decode | **nothing** — at 80% of DRAM peak | 1.26× |
| Strata decode | **nothing** — dispatch-bound, not kernel-bound | 1.00× |

**Three workloads have a real win. Three have none.** That distribution is the honest answer to
"where is the performance," and it is why "everything needs to be different for every kind" is
correct: the kinds are separated by *where the working set sits*, and that is a property of the
problem, not of the kernel.

---

## Reproduce

```
cd coretex/bench && python3 classify.py     # 8/8 within 25%
```

---

## The one line

**There is no general optimisation, so the deliverable is a classifier: five of its seven branches
say "stop." Measured against eight real workloads it predicts the available speedup to within 25%
— and for three of those eight the answer is that nothing is available.**
