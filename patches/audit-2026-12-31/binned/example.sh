#!/usr/bin/env bash
# Small explicit starting points for the Pearson and Poisson regressions.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
export ROOTSYS=$(cd "$1" && pwd)
cd "$2"
export DYLD_LIBRARY_PATH="$ROOTSYS/lib:${DYLD_LIBRARY_PATH:-}"
export LD_LIBRARY_PATH="$ROOTSYS/lib:${LD_LIBRARY_PATH:-}"
export CLING_MODULES_CACHE_PATH="$PWD/pcm"
read -r -a flags <<< "$("$ROOTSYS/bin/root-config" --cflags)"
read -r -a libs <<< "$("$ROOTSYS/bin/root-config" --libs)"
"${CXX:-c++}" "${flags[@]}" -O2 -c "$src/two-bins.cxx" -o two-bins.o
for name in base combined; do
    "${CXX:-c++}" "${flags[@]}" two-bins.o "$name/FitUtil.o" Fitter.o "${libs[@]}" -lMinuit2 -o "$name/two-bins"
    "$name/two-bins" > "$name/two-bins.txt"
    grep -E 'exact=|Fumili strategy=1' "$name/two-bins.txt"
done
