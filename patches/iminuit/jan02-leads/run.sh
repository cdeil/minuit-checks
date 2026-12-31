#!/bin/bash
# Usage: run.sh <directory with base/ (ROOT source) and bin/base/ (standalone Minuit2 build)> <output directory>
set -eu
here=$(cd "$(dirname "$0")" && pwd); src=$1; out=$2
mkdir -p "$out"
for f in "$here"/*.cxx; do
  name=$(basename "$f" .cxx)
  c++ -std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes -I"$src/bin/base/inc" -I"$src/base/math/mathcore/inc" \
    -I"$src/base/core/foundation/inc" "$f" "$src/bin/base/lib/libMinuit2.a" "$src/bin/base/lib/libMinuit2Math.a" -o "$out/$name"
  echo "== $name"
  "$out/$name" 2>/dev/null | grep -v '^[WEI] '
done
