#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
b=${MINUIT_BASE:?Set MINUIT_BASE to the standalone validation directory}
cxx=${CXX:-c++}
flags=(-std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes -Iinclude -I"$b/bin/base/inc" -I"$b/base/math/mathcore/inc" -I"$b/base/core/foundation/inc" -I"$b/base/math/minuit2/src")
libs=("$b/bin/base/lib/libMinuit2.a" "$b/bin/base/lib/libMinuit2Math.a" -pthread)
"$cxx" "${flags[@]}" -c probe.cxx -o probe.o
for v in "$@"; do
   if [[ $v == witness ]]; then
      "$cxx" "${flags[@]}" witness.cxx "${libs[@]}" -o witness
      continue
   fi
   objs=(probe.o)
   if [[ $v != base ]]; then
      "$cxx" "${flags[@]}" -c "$v.cxx" -o "$v.o"
      objs+=("$v.o")
   fi
   if [[ $v == reuse* ]]; then
      "$cxx" "${flags[@]}" -c HessianGradientCalculator.cxx -o HessianGradientCalculator.o
      objs+=(HessianGradientCalculator.o)
   fi
   "$cxx" "${objs[@]}" "${libs[@]}" -o "$v"
done
