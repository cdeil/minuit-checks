#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 2 ]]; then
    echo "Usage: bash run.sh STANDALONE_ROOT OUTPUT_DIRECTORY" >&2
    exit 2
fi
standalone=$(cd "$1" && pwd)
mkdir -p "$2"
output=$(cd "$2" && pwd)
sources=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

probe() {
    local variant=$1
    shift
    local build="$standalone/bin/$variant"
    local binary="$output/state-edges-$variant"
    local flags=(-DMATHCORE_STANDALONE -DROOT_Math_VecTypes)
    while [[ ${1:-} == -D* ]]; do
        flags+=("$1")
        shift
    done
    "${CXX:-c++}" -std=c++17 -O2 "${flags[@]}" \
        -I"$build/inc" -I"$standalone/base/math/mathcore/inc" -I"$standalone/base/core/foundation/inc" \
        "$sources/state-edges.cxx" "$build/lib/libMinuit2.a" "$build/lib/libMinuit2Math.a" -pthread \
        -o "$binary"
    printf '\n%s\n' "$variant"
    for mode; do
        "$binary" "$mode"
    done
}

probe base fixed covariance minos
probe fixed-limit-value fixed
probe minos-covariance minos
for name in restored-state restore-fit; do
    if [[ -d "$standalone/bin/$name" ]]; then
        probe "$name" -DCHECK_RESTORE restore
    fi
done
probe equality-state -DCHECK_EQUALITY equality
for name in import-minimum checked-import import-fit; do
    if [[ -d "$standalone/bin/$name" ]]; then
        probe "$name" -DCHECK_IMPORT covariance import-fixed import-hesse import-scale
    fi
done
