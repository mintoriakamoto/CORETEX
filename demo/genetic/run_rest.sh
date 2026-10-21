#!/usr/bin/env bash
cd /home/user/CORETEX/demo/genetic
for s in 1 2 3 4; do python3 ga_lut.py $s; done
echo GA_DONE
