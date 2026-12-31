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
    local build=$1 source=$2
    shift 2
    local binary="$output/${source%.*}-$build"
    "${CXX:-c++}" -std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
        -I"$standalone/bin/$build/inc" -I"$standalone/base/math/mathcore/inc" \
        -I"$standalone/base/core/foundation/inc" "$sources/$source" "$@" \
        "$standalone/bin/$build/lib/libMinuit2.a" "$standalone/bin/$build/lib/libMinuit2Math.a" \
        -pthread -o "$binary"
    "$binary" > "$binary.txt"
    sed '/^fit /d' "$binary.txt"
}

probe base state.cxx
probe restore-user-state state.cxx -DCHECK_RESTORE
probe minimum-from-user-state state.cxx -DCHECK_MINIMUM
probe value-equality equality.cxx
for name in restored-state restore-fit; do
    if [[ -d "$standalone/bin/$name" ]]; then
        probe "$name" state.cxx -DCHECK_RESTORE -DCHECK_RESTORED
    fi
done
for name in import-minimum checked-import import-fit; do
    if [[ -d "$standalone/bin/$name" ]]; then
        probe "$name" state.cxx -DCHECK_MINIMUM
        probe "$name" import.cxx
    fi
done
if [[ -d "$standalone/bin/equality-state" ]]; then
    probe equality-state equality.cxx -DCHECK_EQUALITY_STATE
fi
probe base diagnostics.cxx
probe seed-start diagnostics.cxx -DCHECK_START
probe contour-status diagnostics.cxx -DCHECK_CONTOUR
if [[ -d "$standalone/bin/seed-evaluated" ]]; then
    probe seed-evaluated diagnostics.cxx -DCHECK_EVALUATED_START
fi

for branch in restore-user-state minimum-from-user-state restored-state restore-fit import-minimum checked-import import-fit; do
    if [[ ! -d "$standalone/bin/$branch" ]]; then
        continue
    fi
    diff -u <(sed -n '/^fit /p' "$output/state-base.txt") <(sed -n '/^fit /p' "$output/state-$branch.txt")
done

for branch in seed-start contour-status seed-evaluated; do
    if [[ ! -d "$standalone/bin/$branch" ]]; then
        continue
    fi
    diff -u <(sed '/^diagnostic /d' "$output/diagnostics-base.txt") \
        <(sed '/^diagnostic /d' "$output/diagnostics-$branch.txt")
done
