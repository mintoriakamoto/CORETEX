#!/bin/bash
# bench_srb_pool.sh <algo> <host:port> <wallet> <seconds>
ALGO=$1; POOL=$2; WALLET=$3; SECS=${4:-200}
LOG=/home/nitro/coretex/results/srb_${ALGO}.log
cd /home/nitro/coins/miners/SRBMiner-Multi-3-7-6
timeout "$SECS" script -qec "./SRBMiner-MULTI --algorithm $ALGO --pool $POOL --wallet $WALLET --password x --disable-cpu" /dev/null 2>&1 \
  | tr -d '\r' | sed -E 's/\x1b\[[0-9;]*[A-Za-z]//g' > "$LOG"
echo "--- $ALGO (${POOL}) ---"
grep -E 'RTX 4050|Hashrate|accepted|Total' "$LOG" | tail -6
