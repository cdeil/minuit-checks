#!/usr/bin/env bash
# Usage: run.sh ROOT_SOURCE BASE_STANDALONE_BIN_DIR SCRATCH_DIR
set -euo pipefail

src=$(cd "${1:?ROOT source directory}" && pwd)
base=$(cd "${2:?standalone base bin directory}" && pwd)
out=${3:?scratch directory}
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$out"
out=$(cd "$out" && pwd)

common=(-std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes
    -I"$base/inc" -I"$src/math/mathcore/inc" -I"$src/core/foundation/inc" -I"$src/math/minuit2/src")

compile_change() {
    local variant=$1 file=$2 stage="$out/change-$1"
    mkdir -p "$stage/math/minuit2/src"
    cp "$src/math/minuit2/src/$file.cxx" "$stage/math/minuit2/src/"
    git -C "$stage" apply --include="math/minuit2/src/$file.cxx" "$here/$variant.patch"
    "${CXX:-c++}" "${common[@]}" -c "$stage/math/minuit2/src/$file.cxx" -o "$out/$variant.o"
}

compile_change hesse-gradient-debug MnHesse
compile_change migrad-line-search-debug VariableMetricBuilder
for variant in base hesse-gradient-debug migrad-line-search-debug fit-diagnostics; do
    inputs=()
    case "$variant" in
        hesse-gradient-debug|migrad-line-search-debug) inputs=("$out/$variant.o");;
        fit-diagnostics) inputs=("$out/hesse-gradient-debug.o" "$out/migrad-line-search-debug.o");;
    esac
    "${CXX:-c++}" "${common[@]}" "$here/sweep.cxx" ${inputs[@]+"${inputs[@]}"} \
        "$base/lib/libMinuit2.a" "$base/lib/libMinuit2Math.a" -o "$out/$variant"
    for round in 1 2 3; do
        for level in 1 3; do
            stem="$out/$variant-$round-$level"
            "$out/$variant" "$round" "$level" > "$stem.tsv" 2> "$stem.log"
        done
    done
done
PYTHONDONTWRITEBYTECODE=1 python3 "$here/summarize.py" "$out"
