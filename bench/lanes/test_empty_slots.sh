#!/bin/sh
# Proves build_lanes.py stops on an empty policy slot, and lanes_kernel.c refuses to compile one.
# Run from bench/lanes: sh test_empty_slots.sh
set -u
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
fails=0
pass() { echo "ok   $1"; }
fail() { echo "FAIL $1"; fails=$((fails + 1)); }

python3 - "$T" <<'PY'
import json, sys
d = json.load(open("lanes.example.json"))
d["lanes"][7]["tools"] = []              # slot 7 left out by accident
json.dump(d, open(sys.argv[1] + "/missing7.json", "w"))
d["lanes"] = d["lanes"][:31]             # only 31 slots
json.dump(d, open(sys.argv[1] + "/short.json", "w"))
PY

if python3 build_lanes.py --spec "$T/missing7.json" --synthetic --out "$T/b1" >"$T/o1" 2>&1; then
  fail "build with an empty slot should stop"
else
  grep -q "slot  7" "$T/o1" && pass "build stops and names slot 7" || fail "build output does not name slot 7"
  [ ! -e "$T/b1/lanes.bin" ] && pass "nothing written when it stops" || fail "files written despite empty slot"
fi

if python3 build_lanes.py --spec "$T/short.json" --synthetic --out "$T/b2" >"$T/o2" 2>&1; then
  fail "build with 31 slots should stop"
else
  grep -q "has 31 lanes" "$T/o2" && pass "build with 31 slots stops and says so" || fail "31-slot message missing"
fi

python3 build_lanes.py --spec "$T/missing7.json" --synthetic --out "$T/b3" --allow-empty >/dev/null 2>&1 \
  && pass "--allow-empty builds anyway" || fail "--allow-empty did not build"
grep -q "LANE_EMPTY_MASK 0x00000080u" "$T/b3/lanes.h" && pass "lanes.h marks slot 7 empty" || fail "LANE_EMPTY_MASK wrong"
if gcc -fsyntax-only -fopenmp -I "$T/b3" -I . lanes_kernel.c 2>"$T/o4"; then
  fail "kernel should refuse to compile with an empty slot"
else
  grep -q "empty policy slots" "$T/o4" && pass "kernel refuses to compile with an empty slot" || fail "wrong compile error"
fi
gcc -fsyntax-only -fopenmp -DALLOW_EMPTY_LANES -I "$T/b3" -I . lanes_kernel.c 2>/dev/null \
  && pass "kernel compiles with -DALLOW_EMPTY_LANES" || fail "override did not compile"

python3 build_lanes.py --spec lanes.example.json --synthetic --out "$T/b5" >/dev/null 2>&1 \
  && grep -q "LANE_EMPTY_MASK 0x00000000u" "$T/b5/lanes.h" && pass "full example spec builds with no empty slots" \
  || fail "full example spec should build clean"

[ $fails -eq 0 ] && echo "\nall checks passed" || echo "\n$fails check(s) FAILED"
exit $fails
