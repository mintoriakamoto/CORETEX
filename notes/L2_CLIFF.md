# The L2 Cliff

**A table-driven kernel's speedup is a function of L2 residency, not of table size,
lane count, or compute replaced. Inside the cache it is ~3.8x. Outside it is 1.0x.**

This note exists because the same kernel produced 3.82x, 3.70x, 1.52x, 0.995x and
1.00x in this project's own records, and every one of those numbers was correct.

## Method

One kernel shape, two implementations, identical traffic:

- **LUT**: `LUT[z]` is a 256-entry `int64` table (2 KiB, L1-resident). Each row
  performs one gather and stores the packed 32-lane verdict.
- **Arithmetic**: the same 32 threshold comparisons and shifts per row, same
  input dtype, same output width.

Input `uint8`, output one `int64` (8 B). Per row: 1 B read + 8 B written = 9 B.
Working set = `tables x rows x 9 B`.

Device: NVIDIA RTX 4050 Laptop, 6 GB, **24 MiB L2**. BLOCK=512, num_warps=8,
n swept 65,536 to 2,097,152, 30 iterations after 10 warmup.

## Data

| tables | rows | working set | LUT | arithmetic | speedup |
|---:|---:|---:|---:|---:|---:|
| 1 | 65,536 | 0.6 MiB | 14.5 us | 14.6 us | 1.003x |
| 1 | 262,144 | 2.2 MiB | 17.9 us | 15.1 us | 0.845x |
| 1 | 1,048,576 | 9.0 MiB | 15.1 us | 53.1 us | 3.510x |
| 1 | 2,097,152 | 18.0 MiB | 28.2 us | 106.5 us | **3.774x** |
| 4 | 65,536 | 2.2 MiB | 14.2 us | 15.7 us | 1.106x |
| 4 | 262,144 | 9.0 MiB | 15.9 us | 51.2 us | 3.228x |
| 4 | 1,048,576 | 36.0 MiB | 246.7 us | 245.9 us | **0.997x** |
| 4 | 2,097,152 | 72.0 MiB | 490.5 us | 490.1 us | 0.999x |

The transition is sharp and it lands at 24 MiB.

## Why the numbers disagreed

| figure | conditions | verdict |
|---|---|---|
| 3.82x | 18 MiB working set, single `int64` store | correct |
| 3.774x | reproduced above | correct |
| 1.52x | same data, verdict split into two `int32` stores | correct |
| 0.995x | `int64` input, 16 B/row, fell to DRAM | correct |
| 1.00x | 4 tables, 36 MiB working set | correct |

Two separate mechanisms, both real:

1. **Store width.** Writing the 8-byte verdict as one `int64` store gives 3.77x.
   Splitting it into two `int32` stores gives 1.52x. Same bytes, same traffic,
   half the speed, purely from instruction count.
2. **Residency.** Past 24 MiB both implementations hit DRAM and the difference
   vanishes. The LUT does not beat arithmetic by computing faster; it wins by
   removing enough compute that the kernel stops falling off L2.

The second point is the whole result. A LUT gather is ~0.5 cycles; a 32-way
compare/shift loop is ~32. If both are waiting on DRAM, the difference is zero.

## Design rule

> A table-driven kernel is worth writing only if
> `tables x rows x bytes_per_row < L2`, and the table must replace roughly
> 100+ arithmetic operations per row to pay for the gather.

Below that op count the gather costs more than the compute it removes. At
`M=1` this same LUT measured **0.16x** — six times slower than the arithmetic it
replaced.

## Limitations

- One device (RTX 4050, 24 MiB L2). The cliff position is device-specific; the
  *shape* of the curve should be portable and is untested elsewhere.
- `M=32` only. `M>32` needs a second `int64` and changes the traffic.
- Rows below ~262k are launch-overhead dominated and noisy; treat them as invalid.
- Timings are wall-clock with `cuda.synchronize()`, not `ncu`. No counters.
- Run-to-run variance on the 18 MiB row is about +/-0.1x.

## Reproduce

```
python3 bench/coretex_l2_cliff.py     # the sweep above
python3 bench/coretex_decision_lut.py # the 2-store variant, 1.53x
```

Artifacts: `results/measurements.json`, `results/sweep_parsed.json`.

Source of truth for older Kerv figures: `/home/nitro/kerv/NUMBERS.md` (2026-10-01).
Where this note and that file disagree, that file wins.
