#!/usr/bin/env bash
# Examine all intermediate combinations of the three changes affecting Pearson fits.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
export ROOTSYS=$(cd "$1" && pwd)
cd "$2"
export DYLD_LIBRARY_PATH="$ROOTSYS/lib:${DYLD_LIBRARY_PATH:-}"
export LD_LIBRARY_PATH="$ROOTSYS/lib:${LD_LIBRARY_PATH:-}"
export CLING_MODULES_CACHE_PATH="$PWD/pcm"
read -r -a flags <<< "$("$ROOTSYS/bin/root-config" --cflags)"
read -r -a libs <<< "$("$ROOTSYS/bin/root-config" --libs)"
for name in chi2-integral-volume pearson-derivatives; do
    mkdir -p "$name-copy"
    "${CXX:-c++}" "${flags[@]}" copy-grid.o "$name/FitUtil.o" Fitter.o bin-data-weights/BinData.o \
        "${libs[@]}" -lMinuit2 -o "$name-copy/grid"
    "$name-copy/grid" > "$name-copy/main.csv" 2> "$name-copy/main.log"
done
python3 "$src/order.py" "$PWD"
