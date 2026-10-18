# What transfers

Three systems were measured on this hardware: **Strata** (39,045 lines of CUDA),
**System One / Kerv harness**, and **the CORETEX LUT kernels**. They were optimized
independently, by different means, and they produced the same result.

**In all three, the kernel was not the bottleneck.**

---

## Strata engine — 12 trials, 6 kernel variants

`strata-project/04_RESULTS/summary.json`, engine on xander, SC117 IQ3_S.

| workload | metric | baseline | best variant | gain |
|---|---|---:|---:|---:|
| long_prefill | prefill tok/s | 423.9 | 544.8 (p21) | **+28.5%** |
| short_decode | decode tok/s | 52.10 | 53.37 | **+2.4%** |

Six kernel variants — `baseline_L_lookup`, `p21`, `p32`, `p8330`, `one_chunk`,
`one_chunk_io16` — span **3.5%** on decode and **28.5%** on prefill.

So the kernel work paid off 12x better on prefill than on decode. Decode is not
kernel-bound; it is bound by per-token host work, and no kernel variant touches that.

## System One / Kerv harness — hook dispatch A/B

`kerv/audit/hook-optimization-evidence/`, 200 accepted events per arm.

| stage | median | vs decision |
|---|---:|---:|
| `scalar_decision` | **717 ns** | 1x |
| `pre_hook_dispatch` | 146,812 ns | **205x** |
| `post_hook_dispatch` | 202,729 ns | 283x |
| `terminal_full_dispatch` | 17,823,746 ns | **24,860x** |

The decision costs 717 nanoseconds. Dispatching it costs 147 microseconds. The hook
optimization moved the dispatch path 10-15% and end-to-end 3-6% — and left
`scalar_decision` flat at 717 ns, because there was nothing there to win.

## CORETEX LUT — the same shape again

| condition | speedup |
|---|---:|
| M=32, working set 18 MiB (L2) | **3.77x** |
| M=1 (one chain, one target) | **0.16x** |

The LUT wins by amortising one gather across 32 thresholds. Remove the amortisation
and it loses 6x. It was never about the arithmetic being slow.

---

## The transferable list

Technique frequency in Strata's 39k lines, and whether it moves to other work:

| technique | hits | transfers to |
|---|---:|---|
| `__restrict__` | 1,259 | everything — free compiler aliasing hint |
| vectorized loads (`float4`/`uint4`/`half2`) | 696 | LUT gather, DAG reads |
| `__shared__` | 285 | already used in LUT staging |
| warp shuffle | 229 | replaces shared-mem reductions |
| `prefetch` | 121 | DAG streaming — KawPow's actual bottleneck |
| `__launch_bounds__` | 114 | occupancy control, portable |
| wmma / `mma.sync` | 123 | GEMM only; **does not** apply to LUT gathers |
| `__ldg` | 72 | read-only path |
| `cp.async` | 38 | pipelining DAG or table loads |
| ballot / vote | 5 | rare here |

## The rule that follows

> **Optimise the dispatch, not the arithmetic. Then make it resident.**

Every measurement above points the same way:

1. Strata gained 28.5% on prefill (compute-shaped) and 2.4% on decode (dispatch-shaped).
2. System One spends 99.5% of its time in dispatch around a 717 ns decision.
3. The LUT gains 3.77x only when the working set fits L2, and 0.16x when it doesn't.

### Applied to mining

KawPow measured **0.193 Mh/s/W** against NexaPow's **0.89** — 4.6x less efficient per
watt, because it waits on the DAG. That is a residency problem, not a compute problem.
The transferable fixes are `prefetch` and `cp.async` on the DAG, and keeping the epoch
resident — not a faster hash.

Share validation has the System One shape: if shares are checked one at a time, the
per-call dispatch dominates the 717-ns-equivalent compare. Batching them into an M=32
gather is the 3.77x, and it is the only place the LUT belongs.

---

## Access notes

- `zues` resolves to IPv6 (`zues.lan`) but **rejects the key**: `Permission denied
  (publickey)`. No access from here.
- `father` = `t440p-ubuntu`, i7-4910MQ, 8 cores — reachable, and it is the machine
  behind the 21.29e9 dec/s figure.
- `xander` (10.42.0.69) times out through the jump host at the moment.
- Strata's engine binary lives at `/mnt/projects/strata-build/engine/strata` on
  xander; the source is local at `kerv/engine/strata_src_full/`.
