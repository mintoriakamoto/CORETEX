#!/usr/bin/env bash
# Fetch the MSU/ORNL power system attack dataset (multiclass CSVs) at a pinned commit.
# Data is not committed to this repo. Usage: grid/fetch_data.sh [dest_dir]
set -euo pipefail

DEST="${1:-grid/data}"
REPO="https://github.com/VictoKu1/IndustrialControlSystemCyberAttackDetectingCourse"
COMMIT="0e07bddd072b96c53dece691270002db5cb689ad"
SUBDIR="Class/multiclass"

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

git clone -q --filter=blob:none --no-checkout "$REPO" "$tmp/src"
git -C "$tmp/src" checkout -q "$COMMIT" -- "$SUBDIR"

mkdir -p "$DEST"
for i in $(seq 1 15); do
  cp "$tmp/src/$SUBDIR/data$i.csv" "$DEST/data$i.csv"
done
(cd "$DEST" && sha256sum data*.csv > SHA256SUMS)
echo "wrote 15 files to $DEST (checksums in $DEST/SHA256SUMS)"
