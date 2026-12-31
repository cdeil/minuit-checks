#!/usr/bin/env bash
# Run in the standalone validation scratch directory.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
out=${1:-finite-inputs}
mkdir -p "$out"
for variant in base profile-check-start; do
    label=base
    if [[ $variant != base ]]; then label=guarded; fi
    for study in cross-check scientific-fit poisson-fit double-well callbacks; do
        exe=$out/$study-$variant
        "${CXX:-c++}" -std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
            -I"bin/$variant/inc" -Ibase/math/mathcore/inc -Ibase/core/foundation/inc \
            "$src/$study.cxx" "bin/$variant/lib/libMinuit2.a" "bin/$variant/lib/libMinuit2Math.a" \
            -pthread -o "$exe"
        "$exe" "$label" > "$exe.txt"
    done
done
"${PYTHON:-python3}" -B "$src/verify.py" "$out"
"${PYTHON:-python3}" -Bu "$src/panel.py" --fits "${FITS:-12000}" > "$out/panel.txt"
tail -1 "$out/panel.txt"
"${PYTHON:-python3}" -B "$src/verify.py" "$out" --panel
