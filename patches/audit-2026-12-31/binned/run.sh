#!/usr/bin/env bash
# Use a release output directory from build.sh.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
export ROOTSYS=$(cd "$1" && pwd)
cd "$2"
export DYLD_LIBRARY_PATH="$ROOTSYS/lib:${DYLD_LIBRARY_PATH:-}"
export LD_LIBRARY_PATH="$ROOTSYS/lib:${LD_LIBRARY_PATH:-}"
export CLING_MODULES_CACHE_PATH="$PWD/pcm"
read -r -a flags <<< "$("$ROOTSYS/bin/root-config" --cflags)"
read -r -a libs <<< "$("$ROOTSYS/bin/root-config" --libs)"
"${CXX:-c++}" "${flags[@]}" -O2 -Wall -Wextra -c "$src/grid.cxx" -o grid.o
for variant in base poisson-bin-volume poisson-bin-integral poisson-bin-value chi2-integral-volume pearson-derivatives combined; do
    "${CXX:-c++}" "${flags[@]}" grid.o "$variant/FitUtil.o" Fitter.o "${libs[@]}" -lMinuit2 -o "$variant/grid"
    "$variant/grid" > "$variant/main.csv" 2> "$variant/main.log"
    wc -l "$variant/main.csv"
    if [[ $variant == poisson-bin-value ]]; then cmp base/main.csv poisson-bin-value/main.csv; fi
    # This pointwise derivative path needs an initialized upper edge.
    if [[ $variant == poisson-bin-integral || $variant == combined ]]; then
        "$variant/grid" poisson-integral > "$variant/integral.csv" 2> "$variant/integral.log"
        wc -l "$variant/integral.csv"
    fi
done
