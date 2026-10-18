#!/bin/bash
# coretex_hashrate_sweep.sh
# lolMiner needs a pty for its stats table AND emits ANSI colour codes.
# script(1) gives the pty; sed strips the escapes before any anchored grep.
cd /home/nitro/coins/miners/lolminer/1.98a
OUT=/home/nitro/coretex/results/hashrate_sweep.jsonl
: > "$OUT"

ALGOS="SHA3X GRAM FLUX UBQHASH ETHASHB3 ETHASH PYRIN PYRINV2 EQUI192_7 EQUI210_9 EQUI144_5_EXCC C29AE C30CTX C31 C32 CR29 AUTOLYKOS2 OCTOPUS"

for A in $ALGOS; do
  echo "=== $A ===" >&2
  RAW=$(timeout 110 script -qec "./lolMiner --benchmark $A" /dev/null 2>&1 \
        | tr -d '\r' | sed -E 's/\x1b\[[0-9;]*[A-Za-z]//g')
  ROW=$(echo "$RAW"   | grep -E '^GPU 0' | tail -1)
  TOTAL=$(echo "$RAW" | grep -E '^Total' | tail -1)
  SPEED=$(echo "$TOTAL" | awk '{print $2}')
  POW=$(echo "$ROW" | awk '{print $11}')
  EFF=$(echo "$ROW" | awk '{print $10}')
  [[ "$SPEED" =~ ^[0-9.]+$ ]] || SPEED=null
  [[ "$POW"   =~ ^[0-9.]+$ ]] || POW=null
  [[ "$EFF"   =~ ^[0-9.]+$ ]] || EFF=null
  NOTE=""
  grep -qi "out of memory" <<< "$RAW" && NOTE="OOM"
  grep -qi "not enough memory" <<< "$RAW" && NOTE="OOM"
  grep -qi "personalization" <<< "$RAW" && NOTE="needs --pers"
  grep -qi "unsupported" <<< "$RAW" && NOTE="unsupported"
  [ "$SPEED" = "null" ] && [ -z "$NOTE" ] && NOTE="no stats table"
  printf '{"algo":"%s","speed_mhs":%s,"power_w":%s,"mhs_per_w":%s,"note":"%s","row":"%s"}\n' \
    "$A" "$SPEED" "$POW" "$EFF" "$NOTE" "$ROW" >> "$OUT"
  echo "$A -> $SPEED Mh/s  ${POW}W  $NOTE" >&2
done
echo "SWEEP_DONE" >&2
