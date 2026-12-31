#!/usr/bin/env bash
# Compare standalone Minuit2 builds from scratch, with and without this patch.
set -euo pipefail

baseline_source=${1:?baseline ROOT source}
baseline_build=${2:?baseline Minuit2 build}
patched_source=${3:?patched ROOT source}
patched_build=${4:?patched Minuit2 build}
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
output=${MATRIX_INFO_OUTPUT:-"$HOME/data/minuit-checks/tasks/matrix-info-1231/compare"}
mkdir -p "$output"

compile() {
    local source=$1
    local build=$2
    local program=$3
    local name=$4
    shift 4
    "${CXX:-c++}" -std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes "$@" \
        -I"$source/math/minuit2/inc" -I"$source/math/mathcore/inc" -I"$source/core/foundation/inc" \
        "$here/$program.cxx" "$build/lib/libMinuit2.a" "$build/lib/libMinuit2Math.a" -o "$output/$program-$name"
    "$output/$program-$name" > "$output/$program-$name.out" 2> "$output/$program-$name.log"
}

for program in probe fit-grid; do
    compile "$baseline_source" "$baseline_build" "$program" baseline
    compile "$patched_source" "$patched_build" "$program" patched -DMINUIT2_POSDEF_CORRECTION
    cmp "$output/$program-baseline.out" "$output/$program-patched.out"
done

awk '{count[$2]++; valid[$2]+=$3} END {for (phase in count) print phase, valid[phase], count[phase]}' \
    "$output/fit-grid-patched.out"
cat "$output/probe-patched.log"
