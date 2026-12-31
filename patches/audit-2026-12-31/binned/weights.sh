#!/usr/bin/env bash
# Compare copy and shared data paths on the same grid. Use the same arguments as build.sh.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
checkout=$(cd "$1" && pwd)
export ROOTSYS=$(cd "$2" && pwd)
gtest=$(cd "$3" && pwd)
cd "$4"
patches=${PATCHES:-$src}
export DYLD_LIBRARY_PATH="$ROOTSYS/lib:${DYLD_LIBRARY_PATH:-}"
export LD_LIBRARY_PATH="$ROOTSYS/lib:${LD_LIBRARY_PATH:-}"
export CLING_MODULES_CACHE_PATH="$PWD/pcm"
read -r -a flags <<< "$("$ROOTSYS/bin/root-config" --cflags)"
read -r -a libs <<< "$("$ROOTSYS/bin/root-config" --libs)"
libs+=(-lMinuit2)
flags+=("-I$gtest/gtest/googletest/include")
tests="$gtest/gt/lib"
if [[ ${DEBUG:-0} == 1 ]]; then
    tests="$gtest/gt-asan/lib"
    flags+=(-g -fsanitize=address -fno-omit-frame-pointer)
else
    flags+=(-O2)
fi
compile() { "${CXX:-c++}" "${flags[@]}" "$@"; }
mkdir -p bin-data-weights all
git -C "$checkout" archive 5a24534344 math/mathcore/src/BinData.cxx math/mathcore/test/testFitter.cxx |
    tar -xf - -C bin-data-weights
(cd bin-data-weights && git apply --whitespace=error -) < "$patches/bin-data-weights.patch"
compile -c bin-data-weights/math/mathcore/src/BinData.cxx -o bin-data-weights/BinData.o
compile -c bin-data-weights/math/mathcore/test/testFitter.cxx -o bin-data-weights/test.o
for phase in before after; do
    extra=()
    if [[ $phase == after ]]; then extra+=(bin-data-weights/BinData.o); fi
    compile bin-data-weights/test.o base/FitUtil.o Fitter.o ${extra[@]+"${extra[@]}"} "${libs[@]}" \
        "$tests/libgtest_main.a" "$tests/libgtest.a" -o "bin-data-weights/$phase"
    if [[ $phase == before ]]; then
        if bin-data-weights/before --gtest_filter=Fitter.CopyWeightedPearsonData >bin-data-weights/before.log 2>&1; then
            echo "Baseline unexpectedly passed the copy test" >&2
            exit 1
        fi
        grep 'FAILED.*CopyWeightedPearsonData' bin-data-weights/before.log
    else
        bin-data-weights/after >bin-data-weights/after.log 2>&1
        grep 'PASSED' bin-data-weights/after.log
    fi
done
if [[ ${DEBUG:-0} == 1 ]]; then exit 0; fi
compile -c "$src/grid.cxx" -o copy-grid.o
for variant in base combined; do
    label=bin-data-weights
    if [[ $variant == combined ]]; then label=all; fi
    compile copy-grid.o "$variant/FitUtil.o" Fitter.o bin-data-weights/BinData.o "${libs[@]}" -o "$label/grid"
    compile copy-grid.o "$variant/FitUtil.o" Fitter.o "${libs[@]}" -o "$label/shared"
    "$label/grid" > "$label/main.csv" 2> "$label/main.log"
    "$label/shared" shared > "$label/shared.csv" 2> "$label/shared.log"
    cmp "$label/main.csv" "$label/shared.csv"
    wc -l "$label/main.csv"
done
