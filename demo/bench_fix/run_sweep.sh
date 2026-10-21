#!/usr/bin/env bash
# Runs every task x method x seed. Results accumulate in results.jsonl.
cd /home/user/CORETEX
for task in digits cancer adult; do
  for method in soft ste; do
    for seed in 0 1 2 3 4; do
      python3 demo/bench_fix/lut_bench.py $task $method $seed > /dev/null 2>&1
    done
  done
done
echo SWEEP_DONE
