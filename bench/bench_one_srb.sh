#!/bin/bash
# bench_one_srb.sh <algo> <seconds>
ALGO=$1
SECS=${2:-75}
STUBLOG=/home/nitro/coretex/results/stub.log
python3 /home/nitro/coretex/bench/stratum_stub.py 3333 $((SECS+30)) > "$STUBLOG" 2>&1 &
STUB=$!
sleep 3
cd /home/nitro/coins/miners/SRBMiner-Multi-3-7-6
timeout "$SECS" script -qec "./SRBMiner-MULTI --algorithm $ALGO --pool 127.0.0.1:3333 --wallet test --password x --disable-cpu" /dev/null 2>&1 \
  | tr -d '\r' | sed -E 's/\x1b\[[0-9;]*[A-Za-z]//g' > "/home/nitro/coretex/results/srb_$ALGO.log"
kill $STUB 2>/dev/null
wait $STUB 2>/dev/null
echo "--- $ALGO ---"
grep -E 'Total|GPU0|GPU 0' "/home/nitro/coretex/results/srb_$ALGO.log" | tail -4
