#!/usr/bin/env bash
# Build the modified MathCore translation units and the corresponding tests.
# A matching built ROOT supplies the rest of the framework.
set -euo pipefail
ulimit -c 0
src=$(cd "$(dirname "$0")" && pwd)
checkout=$(cd "$1" && pwd)
export ROOTSYS=$(cd "$2" && pwd)
gtest=$(cd "$3" && pwd)
mkdir -p "$4"
out=$(cd "$4" && pwd)
patches=${PATCHES:-$src}
export DYLD_LIBRARY_PATH="$ROOTSYS/lib:${DYLD_LIBRARY_PATH:-}"
export LD_LIBRARY_PATH="$ROOTSYS/lib:${LD_LIBRARY_PATH:-}"
export CLING_MODULES_CACHE_PATH="$out/pcm"
mkdir -p "$out/pcm"
cd "$out"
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
topics=(poisson-bin-volume poisson-bin-integral chi2-integral-volume pearson-derivatives)
python3 "$src/value.py" "$checkout" > poisson-bin-value.patch
for label in base "${topics[@]}" poisson-bin-value combined; do
    mkdir -p "$label"
    git -C "$checkout" archive 5a24534344 math/mathcore/src/{FitUtil,Fitter}.cxx \
        math/mathcore/test/{testGradientFitting,testFitter}.cxx | tar -xf - -C "$label"
    if [[ $label == combined ]]; then
        for change in "${topics[@]}"; do
            (cd "$label" && git apply --whitespace=error -) < "$patches/$change.patch"
        done
    elif [[ $label == poisson-bin-value ]]; then
        (cd "$label" && git apply --whitespace=error -) < poisson-bin-value.patch
    elif [[ $label != base ]]; then
        (cd "$label" && git apply --whitespace=error -) < "$patches/$label.patch"
    else
        compile -c base/math/mathcore/src/Fitter.cxx -o Fitter.o
    fi
    compile -c "$label/math/mathcore/src/FitUtil.cxx" -o "$label/FitUtil.o"
    case "$label" in
      poisson-bin-value) unit=testGradientFitting; filter=GradientFitting.PoissonBinContributions ;;
      poisson-bin-volume) unit=testFitter; filter=Fitter.FumiliPoissonBinVolumes ;;
      poisson-bin-integral) unit=testGradientFitting; filter=GradientFitting.FumiliPoissonBinIntegral ;;
      chi2-integral-volume) unit=testGradientFitting; filter=GradientFitting.FumiliChi2BinIntegralAndVolume ;;
      pearson-derivatives) unit=testGradientFitting; filter=GradientFitting.PearsonChi2DerivativesAndFit ;;
      *) continue ;;
    esac
    compile -c "$label/math/mathcore/test/$unit.cxx" -o "$label/test.o"
    for phase in before after; do
        variant=$label
        if [[ $phase == before ]]; then variant=base; fi
        compile "$label/test.o" "$variant/FitUtil.o" Fitter.o "${libs[@]}" \
            "$tests/libgtest_main.a" "$tests/libgtest.a" -o "$label/$phase"
        log="$label/$phase.log"
        if [[ $phase == before ]]; then
            if "$label/before" --gtest_filter="$filter" > "$log" 2>&1; then
                echo "Unexpected baseline pass for $label" >&2
                exit 1
            fi
            grep -m1 -F "[ RUN      ] $filter" "$log"
            if [[ $label == poisson-bin-integral ]]; then
                grep -iEm1 'segmentation violation|CalculateGradientIntegral' "$log"
            else
                grep -m1 -F "[  FAILED  ] $filter" "$log"
            fi
        else
            "$label/after" > "$log" 2>&1
            grep -F '[  PASSED  ]' "$log"
        fi
    done
done
