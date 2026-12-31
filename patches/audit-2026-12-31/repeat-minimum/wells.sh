#!/usr/bin/env bash
# Run from a standalone validation scratch directory.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
out=${1:-repeat-minimum}
mkdir -p "$out"
for name in base minos-retry-state minos-retry-refit; do
    libs=bin/$name/lib
    "${CXX:-c++}" -std=c++17 -O2 -ffp-contract=off -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
        -I"bin/$name/inc" -Ibase/math/mathcore/inc -Ibase/core/foundation/inc \
        "$src/wells.cxx" "$libs/libMinuit2.a" "$libs/libMinuit2Math.a" -pthread -o "$out/wells-bin-$name"
    for recovery in 0 1 2 3; do
        "$out/wells-bin-$name" "${FITS:-2000}" "$recovery" > "$out/wells-$recovery-$name.txt"
    done
done
for name in minos-retry-state minos-retry-refit; do
    "${PYTHON:-python3}" -B "$src/wells.py" "$out" "$name" > "$out/$name.tsv"
done
