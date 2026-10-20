#!/usr/bin/env bash
# Reproduce demo/accuracy. CPU only. Needs python3 with numpy and scikit-learn, gcc with OpenMP and AVX-512.
set -euo pipefail
cd "$(dirname "$0")"
python3 -I accuracy.py                                   # writes results.json, rule_k2_bc.txt (~75 s)
gcc -O3 -march=native -fopenmp -Wall -Wextra -o kernel_int kernel_int.c
./kernel_int rule_k2_bc.txt 100000000                    # integer kernel, 1e8 rows, checks + best-of-7
python3 -I bench_mlp.py                                  # sklearn MLP predict throughput + tile check
