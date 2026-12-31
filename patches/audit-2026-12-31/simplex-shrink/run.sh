#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
reference="$(cd "$1" && pwd)"
cxx="${CXX:-c++}"
flags=(-std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes
       -I"$reference/bin/base/inc" -I"$reference/base/math/mathcore/inc" -I"$reference/base/core/foundation/inc")
libs=("$reference/bin/base/lib/libMinuit2.a" "$reference/bin/base/lib/libMinuit2Math.a" -pthread)
mkdir -p build
"$cxx" "${flags[@]}" -c heldout.cxx -o build/heldout.o
"$cxx" "${flags[@]}" -c minimal.cxx -o build/minimal.o
"$cxx" build/heldout.o "${libs[@]}" -o build/base
"$cxx" build/minimal.o "${libs[@]}" -o build/minimal-base
mkdir -p math/minuit2/src
cp "$reference/base/math/minuit2/src/SimplexBuilder.cxx" math/minuit2/src/
git apply --include='math/minuit2/src/SimplexBuilder.cxx' simplex-shrink.patch
cp math/minuit2/src/SimplexBuilder.cxx build/
"$cxx" "${flags[@]}" -c build/SimplexBuilder.cxx -o build/shrink.o
"$cxx" build/heldout.o build/shrink.o "${libs[@]}" -o build/shrink
"$cxx" build/minimal.o build/shrink.o "${libs[@]}" -o build/minimal-shrink
./build/base > build/base.csv &
base_pid=$!
./build/shrink > build/shrink.csv &
shrink_pid=$!
wait "$base_pid"
wait "$shrink_pid"
python3 compare.py build/base.csv build/shrink.csv > evidence.txt
if [[ ${MINIMAL_SWEEP:-0} == 1 ]]; then
   ./build/minimal-base > build/minimal-base.csv &
   base_pid=$!
   ./build/minimal-shrink > build/minimal-shrink.csv &
   shrink_pid=$!
   wait "$base_pid"
   wait "$shrink_pid"
   python3 compare-minimal.py build/minimal-base.csv build/minimal-shrink.csv > minimal-summary.txt
fi
if [[ ${ALTERNATIVES:-0} == 1 ]]; then
   python3 alternatives.py
   for variant in capped centroid; do
      "$cxx" "${flags[@]}" -c "build/$variant.cxx" -o "build/$variant.o"
      "$cxx" build/heldout.o "build/$variant.o" "${libs[@]}" -o "build/$variant"
      "$cxx" build/minimal.o "build/$variant.o" "${libs[@]}" -o "build/minimal-$variant"
      "./build/$variant" > "build/$variant.csv"
      python3 compare.py build/base.csv "build/$variant.csv" > "$variant-evidence.txt"
   done
fi
if [[ ${ALTERNATIVES:-0} == 1 ]]; then
   cp "$reference/base/math/minuit2/src/CombinedMinimumBuilder.cxx" math/minuit2/src/
   git apply --include='math/minuit2/src/CombinedMinimumBuilder.cxx' combined-fallback-calls.patch
   cp math/minuit2/src/CombinedMinimumBuilder.cxx build/
   "$cxx" "${flags[@]}" -c build/CombinedMinimumBuilder.cxx -o build/accounting.o
   "$cxx" build/heldout.o build/shrink.o build/accounting.o "${libs[@]}" -o build/accounting
   ./build/accounting > build/accounting.csv
   python3 compare.py build/base.csv build/accounting.csv > accounting-evidence.txt
fi
bash witnesses.sh > witnesses.txt
