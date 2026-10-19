#!/bin/bash
# stackscreen.sh <dir> [extra -I flags...]
# Screen every C/C++ file in a directory for addressable state: compile with
# -fstack-usage and rank functions by stack frame size. A hash whose core
# function has a large frame keeps its state in memory; a 0-byte frame is
# already resident and has nothing to win.
#
# Same signal as `nvcc -Xptxas -v` on GPU. Different toolchain, same question.
set -u
D="${1:?usage: stackscreen.sh <dir> [includes...]}"; shift
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
ok=0; fail=0
for f in "$D"/*.c; do
  [ -e "$f" ] || continue
  gcc -O3 -fstack-usage -I"$D" "$@" -c "$f" -o "$T/$(basename "$f").o" 2>/dev/null \
    && ok=$((ok+1)) || fail=$((fail+1))
done
for f in "$D"/*.cpp; do
  [ -e "$f" ] || continue
  g++ -O3 -fstack-usage -I"$D" "$@" -c "$f" -o "$T/$(basename "$f").o" 2>/dev/null \
    && ok=$((ok+1)) || fail=$((fail+1))
done
echo "compiled ok=$ok fail=$fail"
echo
printf "%-10s %10s  %s\n" "file" "bytes" "largest function"
for su in "$T"/*.su; do
  [ -e "$su" ] || continue
  line=$(sort -t$'\t' -k2 -rn "$su" | head -1)
  bytes=$(printf '%s' "$line" | cut -f2)
  fn=$(printf '%s' "$line" | cut -f1 | awk -F: '{print $NF}')
  [ -z "$bytes" ] && continue
  printf "%-10s %10s  %s\n" "$(basename "$su" .su)" "$bytes" "$fn"
done | sort -k2 -rn
