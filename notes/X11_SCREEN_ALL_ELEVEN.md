# All 11 X11 components, screened in 30 seconds

## What was done

`bench/stackscreen.sh` compiles every C/C++ file in a directory with `-fstack-usage` and ranks
functions by stack frame size. A hash whose core function has a large frame keeps its state in
memory; a 0-byte frame is already resident and has nothing to win.

Same signal as `nvcc -Xptxas -v` on the GPU. Different toolchain, same question.

Run against the DASH X11 tree — all eleven components of X11 in one directory:

| # | component | largest frame | core function |
|---:|---|---:|---|
| 1 | **shavite** | **2,048 B** | `Compress` |
| 2 | **simd** | **1,248 B** | `compress_big` |
| 3 | **blake** | **1,088 B** | `blake64` |
| 4 | **groestl** | **800 B** | `groestl_big_core` |
| 5 | luffa | 416 B | `luffa5_close` |
| 6 | echo | 368 B | `echo_big_compress` |
| 7 | keccak | 320 B | `keccak_core` |
| 8 | bmw | 320 B | `sph_bmw512_addbits_and_close` |
| 9 | skein | 240 B | `skein_big_close` |
| 10 | jh | 240 B | `jh_core` |
| 11 | cubehash | 208 B | `sph_cubehash512` |
| | **total** | **7,296 B** | |

**Eleven of eleven keep their state in memory. Not one is already resident.**

## The concentration

| subset | bytes | share |
|---|---:|---:|
| top 1 (shavite) | 2,048 | 28.1% |
| **top 3** (shavite, simd, blake) | **4,384** | **60.1%** |
| top 4 (+ groestl) | 5,184 | 71.1% |
| all 11 | 7,296 | 100% |

**Three of eleven components carry 60% of the addressable-state traffic.** If you are going to
rewrite any of X11, the order is decided: shavite, simd, blake, groestl — and the other seven are
worth less than the first two combined.

That is the whole point of a screen. Reading the source tells you eleven hashes all look similar.
Compiling tells you where 60% of the cost is.

## Why the ranking is plausible

The big three are the ones whose state is genuinely wide:

- **shavite** holds 16 × 32-bit chaining words plus a 16-word message block, and its
  `CompressElement` takes 8 references plus a schedule pointer — 2,048 B of frame.
- **simd** runs an FFT over a 16-word message with several 16-word temporaries — 1,248 B.
- **blake** holds a 16-word chain plus a 16-word schedule and 4 salt words — 1,088 B.
- **cubehash** is the smallest because its state is only 32 words and its round is fully unrolled.

The frame size tracks the number of words the round needs live at once, which is the same quantity
that decides whether they fit in registers.

## What this does and does not establish

**Establishes:** every X11 component has addressable state; the ranking; that 3 of 11 carry 60%.

**Does not establish:** the speedup. These are **CPU** stack frames from `gcc -fstack-usage`. The
GPU equivalent is `ptxas` and the numbers will not transfer — the register file is 255 registers
per thread and the frame is per-thread, so a 2,048-byte frame is 256 words, which will not fit in
registers no matter what you do. **shavite may be unfixable on a GPU**, and that is a different
conclusion from "shavite is the best target."

The honest next step is to compile the three largest as CUDA kernels and read their `ptxas` stack
frame. If shavite's frame does not shrink when the state is named, it is a scratch-buffer problem,
not a residency problem, and the target moves to simd.

## Reproduce

```
cd coretex/bench
S=/home/nitro/coins/corpus/DASH\(2014\)/dashcore-24.0.0-rc.1.tar/dashcore-24.0.0-rc.1/src
bash stackscreen.sh "$S/crypto/x11" -I"$S"
```

Works on any directory of C/C++ hashes. The corpus has 233 hash-implementation files across 20+
PoW families; this is the tool for triaging them, and X11 is the one that was already known to be
the largest single target.
