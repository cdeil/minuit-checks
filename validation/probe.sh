#!/usr/bin/env bash
# Compile one C++ probe against a specific check.sh output.
set -euo pipefail
name=${1:?Usage: probe.sh VARIANT SOURCE OUTPUT [EXTRA FLAGS]}
src=${2:?source file}
out=${3:?output path}
shift 3
[[ "$name" =~ ^[a-z0-9][a-z0-9-]*$ && -f $src && -d bin/$name/inc ]] || exit 2
c++ -std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
    -I"bin/$name/inc" -Ibase/math/mathcore/inc -Ibase/core/foundation/inc \
    "$@" "$src" "bin/$name/lib/libMinuit2.a" "bin/$name/lib/libMinuit2Math.a" -pthread -o "$out"
