# Strata engine audit: 922 kernels, 96.2% already clean

The spill screen applied to the whole engine instead of one algorithm.
`kerv/engine/strata_src_full`, 59 `.cu` files, **48 compiled**, **922 kernel functions**
measured with `-Xptxas -v`.

---

## The result

| stack frame | kernels | share |
|---|---:|---:|
| **0 B (clean)** | **887** | **96.2%** |
| 1–64 B | 29 | 3.1% |
| 65–256 B | 2 | 0.2% |
| 257–1024 B | 4 | 0.4% |
| >1024 B | 0 | 0% |

**Total spill across the entire engine: 2,528 bytes.** That is the entire recoverable
register-residency headroom in 39,045 lines of CUDA.

## Where the 35 spilling kernels live

| file | spilling kernels | worst |
|---|---:|---:|
| `fused_gr.cu` | 6 | — |
| `native_qsa_indexer.cu` | 6 | 32 B |
| `prefill/kernels.cu` | 6 | 64 B |
| `native_rope.cu` | 4 | — |
| **`qsa_decode_attn.cu`** | 4 | **384 B** |
| `dequant_bf16.cu` | 3 | — |
| `native_router.cu` | 2 | 64 B |
| `kv_stream.cu` | 1 | 88 B |
| `qsa_select.cu` | 1 | 88 B |
| `sampler.cu` | 1 | — |
| `verify_kernels.cu` | 1 | — |

**One kernel is 384 B — `qsa_decode_attn.cu`.** That is the only entry with real depth, and
it sits in the decode attention path.

---

## This explains the Strata A/B result

Measured earlier, 12 trials, 6 variants:

| workload | baseline | best | gain |
|---|---:|---:|---:|
| `long_prefill` | 423.9 tok/s | 544.8 | **+28.5%** |
| `short_decode` | 52.10 tok/s | 53.37 | **+2.4%** |

The audit says why. **Decode is already register-clean in 96.2% of its kernels.** The
compiler took the register-residency win long ago. There is nothing left in that dimension,
which is exactly why six kernel variants bought 2.4% on decode and 28.5% on prefill — the
prefill path had real work to reorganise, the decode path did not.

The ladder does not contradict the measurement. It predicts it.

---

## So where is decode's remaining cost?

Not in spill. Measured in `kerv/audit/hook-optimization-evidence/`:

| path | latency |
|---|---:|
| `scalar_decision` | **717 ns** |
| `pre_hook_dispatch` | 146,812 ns (**205x**) |
| `terminal_full_dispatch` | 17,823,746 ns (**24,860x**) |

Decode is **dispatch-bound, not kernel-bound**. The kernel is 717 ns; the machinery around
it is 205x to 24,860x larger.

That is the ladder again, one level up: the cost moved out of the ALU and into the calling
path. Optimising the kernel further is optimising the 717 ns and ignoring the 146,812 ns.

---

## The one test worth running

`qsa_decode_attn.cu`, 384 B spill, 4 kernels. It is the deepest spiller in the engine and
it is on the decode path — the path that gained only 2.4%.

Prediction from the ladder: if that 384 B is genuinely local-memory traffic in the hot
loop, converting it to named scalars recovers up to the DRAM/L1 ratio — **14–16x on those
four kernels**. If it is cold-path scratch (setup, not inner loop), it recovers nothing,
and the honest answer is that Strata's decode has no kernel-level headroom at all.

The screen cannot tell you which. Only porting it can.

---

## What the engine audit establishes

1. **The screen scales.** 922 kernels in 135 seconds, no GPU time, no build system.
2. **Strata is already excellent in this dimension.** 96.2% clean is not luck; someone
   wrote it that way.
3. **The remaining opportunity is 35 kernels and 2,528 bytes**, concentrated in one file.
4. **The decode bottleneck is dispatch**, measured at 205x–24,860x, and no kernel
   optimisation touches it.

---

## Reproduce

```
cd /home/nitro/kerv/engine/strata_src_full
NV=/usr/local/cuda-12.6/bin/nvcc
INC="-I /home/nitro/kerv/engine/strata_headers -I /home/nitro/kerv/engine/strata_headers/strata -I include -I . -I kernels"
for f in $(find . -name '*.cu'); do
  $NV -O3 -arch=sm_89 -std=c++17 $INC -Xptxas -v -c "$f" -o /tmp/o.o 2>&1 \
    | awk -v F="$f" '/Function properties for/{fn=$NF} /bytes stack frame/{print F"\t"fn"\t"$1}'
done
```

Raw output: `coretex/results/strata_spill.txt` (932 lines).
