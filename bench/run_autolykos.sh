#!/bin/bash
# Usage: WALLET=<addr> [POOL=host:port] [MINER_DIR=...] [OUT=...] ./run_autolykos.sh
# Wallet is taken from the environment so no address is committed to the repo.
set -euo pipefail
: "${WALLET:?set WALLET to your payout address}"
POOL="${POOL:-erg.2miners.com:8888}"
MINER_DIR="${MINER_DIR:-$HOME/coins/miners/SRBMiner-Multi-3-7-6}"
OUT="${OUT:-$(pwd)/../results/srb_autolykos2.log}"

cd "$MINER_DIR"
timeout 300 script -qec "./SRBMiner-MULTI --algorithm autolykos2 --pool $POOL --wallet $WALLET --password x --disable-cpu" /dev/null 2>&1 \
  | tr -d '\r' | sed -E 's/\x1b\[[0-9;]*[A-Za-z]//g' > "$OUT"
echo DONE_AUTOLYKOS >> "$OUT"
