#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
b=${MINUIT_BASE:?Set MINUIT_BASE to the standalone validation directory}
py=${PYTHON:-python3}
cxx=${CXX:-c++}
flags=(-std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes -I"$b/bin/base/inc" -I"$b/base/math/mathcore/inc" -I"$b/base/core/foundation/inc" -I"$b/base/math/minuit2/src")
libs=("$b/bin/base/lib/libMinuit2.a" "$b/bin/base/lib/libMinuit2Math.a" -pthread)
"$py" -B make.py
"$cxx" "${flags[@]}" -c probe.cxx -o probe.o
for v in base compare shrink shrinklarge adapt mild;do
    objs=(probe.o)
    if [[ $v != base ]];then
       "$cxx" "${flags[@]}" -c "$v.cxx" -o "$v.o"
       objs+=("$v.o")
    fi
    "$cxx" "${objs[@]}" "${libs[@]}" -o "$v"
    "./$v" >"$v.dat"
    echo "$v" $(wc -l <"$v.dat")
done
"$py" -B score.py
