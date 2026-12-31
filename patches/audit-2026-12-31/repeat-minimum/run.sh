#!/usr/bin/env bash
# Run from a standalone validation scratch directory.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
out=${1:-repeat-minimum}
mkdir -p "$out"
for name in base minos-retry-state; do
    libs=bin/$name/lib
    for study in repeat-minimum grid; do
        "${CXX:-c++}" -std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
            -I"bin/$name/inc" -Ibase/math/mathcore/inc -Ibase/core/foundation/inc \
            "$src/$study.cxx" "$libs/libMinuit2.a" "$libs/libMinuit2Math.a" \
            -pthread -o "$out/$study-$name"
    done
    result=0
    "$out/repeat-minimum-$name" || result=$?
    if [[ $name == base ]]; then test "$result" = 1; else test "$result" = 0; fi
    "$out/grid-$name" > "$out/first-$name.txt"
    "$out/grid-$name" again > "$out/next-$name.txt"
done
"${PYTHON:-python3}" -B "$src/compare.py" "$out"
