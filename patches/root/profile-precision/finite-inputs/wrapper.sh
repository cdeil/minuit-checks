#!/usr/bin/env bash
# Run in the standalone validation scratch directory.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
out=${1:-wrapper-study}
if (( $# > 0 )); then shift; fi
if (( $# == 0 )); then set -- base profile-check-start profile-step-floor profile-step-scale; fi
mkdir -p "$out"
p=${PYTHON:-python3}
for variant in "$@"; do
    exe=$out/wrapper-$variant
    "${CXX:-c++}" -std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
        -I"bin/$variant/inc" -Ibase/math/mathcore/inc -Ibase/core/foundation/inc \
        "$src/wrapper.cxx" "bin/$variant/lib/libMinuit2.a" "bin/$variant/lib/libMinuit2Math.a" \
        -pthread -o "$exe"
    "$exe" > "$out/panel-$variant.txt"
    "$exe" shifts > "$out/shifts-$variant.txt"
    for c in 0 .2 .3; do
        "$exe" 1 0 0 0 120 "$c" .00323 .03125 4 > "$out/well-$variant-$c.txt"
    done
    "$exe" 1 0 0 0 120 0 .00323 .03125 0 > "$out/bowl-$variant.txt"
    if [[ $variant != base ]]; then
        "$p" -B "$src/compare.py" "$out/panel-base.txt" "$out/panel-$variant.txt" > "$out/panel-$variant.compare"
        "$p" -B "$src/levels.py" "$out/panel-base.txt" "$out/panel-$variant.txt" > "$out/levels-$variant.txt"
        "$p" -B "$src/shifts.py" "$out/shifts-base.txt" "$out/shifts-$variant.txt"
    fi
done
