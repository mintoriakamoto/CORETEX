# Autotune result (2026-10-21): chunk-size sweep, count-only kernel, 4 threads

Hardware (from detect.py -> hardware_profile.json): Intel Xeon @ 2.80 GHz, 4 logical CPUs, L1d 32 KiB,
L2 1 MiB, L3 33 MiB shared, AVX-512 F/BW/VL/VNNI, avx512_vpopcntdq ABSENT, no NVIDIA GPU (GPU profile: not present).

Sweep (tune.py -> tuned_profile.json), n = 2^27, median-style best of 5, every candidate exact (count MATCH):
| chunk (32-lane blocks) | rate |
|---|---|
| 64    | 12.42e9/s |
| 256   | 17.88e9/s |
| 1024  | 22.05e9/s |
| 4096  | 21.60e9/s |
| 8192  | 22.54e9/s |
| 16384 | 17.75e9/s |
| 65536 | 21.67e9/s |

Reading (stated honestly):
- The real signal: chunks below ~1024 blocks are clearly slower (scheduling overhead), and 16384 dips.
- Chunks 1024-65536 form a PLATEAU at 21.6-22.5e9/s. The 8192 "selection" is ~4% above neighbours, which is
  inside run-to-run spread. It is NOT established as the optimum. Treat the plateau, not the single argmax, as the result.
- Tuner rule: a candidate is kept only if its count matches the independent recount. All 7 were exact.

Not done here: no GPU detection or tuning (no card in this container); no L2/L3 blocking sweep beyond chunking;
no run-to-run variance reported beyond best-of-5. A GPU profile needs nvidia-smi on a machine with a card.

Consciousness/brain-frequency targeting is not part of this tuner and is not measured by it.
