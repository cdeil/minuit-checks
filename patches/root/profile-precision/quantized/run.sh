#!/usr/bin/env bash
# Run in a validation-1231 scratch directory after check.sh base.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
out=${1:-quantized}
py=${PYTHON:-python3}
mkdir -p "$out"
"${CXX:-c++}" -std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
    -Ibin/base/inc -Ibase/math/mathcore/inc -Ibase/core/foundation/inc \
    "$src/quantized.cxx" bin/base/lib/libMinuit2.a bin/base/lib/libMinuit2Math.a \
    -pthread -o "$out/fit"
"$out/fit" > "$out/quantized.csv"
"$py" -B "$src/reference.py" "$out/quantized.csv"
"$py" -B "$src/score.py" "$out/quantized.csv"
