# X11 screen + second confirmation of the ladder

## The screen

Four X11 components compiled with array state, `-Xptxas -v`, reading only the stack frame.
No GPU time needed.

| component | state | stack frame | registers | verdict |
|---|---|---:|---:|---|
| **Skein** | 8 x u64 | **128 B** | 48 | **spills — headroom** |
| Groestl | 8 x u64 | 0 B | 40 | clean |
| JH | 16 x u64 | 0 B | 72 | clean |
| Luffa | 8 x u64 | 0 B | 30 | clean |

**One of four spills.** The screen costs one compile and predicts which components have
headroom before any benchmarking.

Caveat: these four are *structural proxies* — faithful state shape and round structure, not
the full sphlib implementations. The stack frame is the meaningful output; the screen
identifies candidates, it does not measure hashrates.

---

## The real test: Threefish-512, array vs named scalars

Full 72-round Threefish-512 (18 groups x 4 rounds, 19 subkey injections), same math both
ways, run on the same data.

| | stack frame | registers | rate |
|---|---:|---:|---:|
| array state `uint64_t d[8]` | **160 B** | — | 137.53 MH/s |
| named scalars `d0..d7` | **0 B** | — | **2205.77 MH/s** |

**16.04x. Outputs BIT-EXACT (`f288929a71d261b8` both).**

---

## Does it match the ladder?

| quantity | value |
|---|---:|
| predicted: DRAM/L1 latency ratio (measured by pointer chase) | **14.3x** |
| observed: keccak array → scalars | **14.2x** |
| observed: Threefish array → scalars | **16.04x** |

Three numbers, two independent algorithms, same band. The register-residency gain is the
price of one level of the memory hierarchy — **14–16x on this GPU.**

---

## The bug that made it look better than it was

The first correct-looking run reported **56.84x**. It was wrong.

I had generated the permutation block as an **identity** instead of applying
P = [2,1,4,7,6,5,0,3]. The scalar version was doing less work than the array version, so it
looked 3.5x faster than the truth.

Fixing the permutation dropped it to 16.04x — which *matches the independent prediction*.
A result that beats the theory by 3.5x is a bug, not a discovery. The prediction is what
caught it.

**Bug count this session: four.** rho/pi reversed (keccak), operator precedence (SHA-256),
print byte order (BLAKE3), identity permutation (Threefish). Every one produced a
plausible number. Two of them produced numbers that looked *good*.

---

## What this means for X11

X11 chains eleven permutations. The screen says most of them are already clean at the
array level, so the register win is concentrated in the ones that spill — Skein being the
confirmed case at 16x.

That is the useful shape of the answer: **X11 does not need eleven optimisations. It needs
the one or two components that spill, and a compile pass tells you which.**

---

## Honest limits

- The Skein figure is **array vs scalar**, verified bit-exact against each other. It is
  **not** verified against an external Skein-512 test vector, so 2205.77 MH/s is not a
  claimed Skein hashrate — it is the measured cost of the same computation at two data
  placements.
- Three of the four screen entries are structural proxies, not full implementations.
- One GPU, one clock state. The 14–16x band is specific to this 4050 at 3,105 MHz.
- The ratio holds for state that spills to local memory. It does not apply to scrypt
  (memory-hard), Ethash/KawPow (DRAM DAG), Cuckoo (graph), or Equihash (sort).

---

## Reproduce

```
cd coretex/bench
N=/usr/local/cuda-12.6/bin/nvcc
$N -O3 -arch=sm_89 -Xptxas -v -c x11_screen.cu -o /tmp/x.o        # per-component stack frames
$N -O3 -arch=sm_89 -Xptxas -v -c skein_array_vs_scalar.cu -o /tmp/s.o  # 160 B vs 0 B
$N -O3 -arch=sm_89 -o /tmp/sk skein_array_vs_scalar.cu && /tmp/sk      # BIT-EXACT, ~16x
```
