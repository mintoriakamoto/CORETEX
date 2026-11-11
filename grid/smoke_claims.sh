#!/usr/bin/env bash
# smoke_claims.sh — local reproduction of the CI claim checks.
# Run from the repo root after cloning and fetching grid/data/.
#
# Usage: bash grid/smoke_claims.sh
#
# Requires: gcc, python3 (3.11+), numpy, pandas, scikit-learn.
# Install deps: pip install numpy pandas scikit-learn

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO_ROOT"

echo "=== Step 1: pytest suite ==="
python -m pytest grid/

echo ""
echo "=== Step 2: core integer kernel ==="
gcc -O3 -march=native bench/dec_int_repro.c -o /tmp/dec
/tmp/dec
echo "kernel exit 0 — OK"

echo ""
echo "=== Step 3: grid experiments ==="
PYTHONPATH="$REPO_ROOT" python -m grid.run_experiments grid/data
cp grid/results.json /tmp/results.json
echo "results written to /tmp/results.json"

echo ""
echo "=== Step 4: assert exactness ==="
python -c "
import json, sys
with open('/tmp/results.json') as f:
    r = json.load(f)
ex = r['binary']['exactness']
test_mm  = ex['test_mismatches']
fuzz_mm  = ex['fuzz_mismatches']
print(f'test_mismatches={test_mm}  fuzz_mismatches={fuzz_mm}')
if test_mm != 0 or fuzz_mm != 0:
    print('FAIL: non-zero mismatches', file=sys.stderr)
    sys.exit(1)
print('PASS: exactness verified')
"

echo ""
echo "All smoke checks passed."
