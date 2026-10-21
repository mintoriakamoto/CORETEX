#!/usr/bin/env bash
cd /home/user/CORETEX/demo/genetic
while pgrep -f "ga_lut.py 0" >/dev/null; do sleep 20; done
for s in 1 2 3 4; do python3 ga_lut.py $s; done
echo GA_DONE
