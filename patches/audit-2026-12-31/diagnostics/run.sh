#!/usr/bin/env bash
# Usage: run.sh ROOT_SOURCE STANDALONE_BIN_DIR OUTPUT_DIR
# ROOT_SOURCE has math/mathcore/inc and core/foundation/inc.
# STANDALONE_BIN_DIR has base, contour-status, seed-start and hesse-analytical-calls
# subdirectories, plus all-fixed-calls, hesse-wrapper-status and minos-last-status.
# Each has inc/Minuit2 and lib/libMinuit2{,Math}.a.
set -euo pipefail

src=$(cd "${1:?ROOT source directory}" && pwd)
builds=$(cd "${2:?standalone bin directory}" && pwd)
out=${3:?output directory}
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$out"

compile() {
    local variant=$1 source=$2 output=$3
    shift 3
    "${CXX:-c++}" -std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
        -I"$builds/$variant/inc" -I"$src/math/mathcore/inc" -I"$src/core/foundation/inc" \
        "$@" "$here/$source.cxx" "$builds/$variant/lib/libMinuit2.a" \
        "$builds/$variant/lib/libMinuit2Math.a" -o "$out/$output"
}

for variant in base contour-status seed-start; do
    flags=()
    case "$variant" in
        contour-status) flags=(-DCHECK_CONTOUR_STATUS);;
        seed-start) flags=(-DCHECK_SEED_START);;
    esac
    compile "$variant" measure "measure-$variant" ${flags[@]+"${flags[@]}"}
    compile "$variant" probe "probe-$variant" ${flags[@]+"${flags[@]}"}
    "$out/probe-$variant" 0 > "$out/probe-$variant.txt" 2> "$out/probe-$variant-level0.log"
    for batch in 0 1 2; do
        "$out/measure-$variant" "$batch" > "$out/measure-$variant-$batch.txt" 2> "$out/measure-$variant-$batch.log"
        if [[ $variant != base ]]; then
            cmp "$out/measure-base-$batch.txt" "$out/measure-$variant-$batch.txt"
        fi
        cat "$out/measure-$variant-$batch.log"
    done
done
"$out/probe-base" 1 > /dev/null 2> "$out/probe-base-level1.log"
"$out/probe-base" 2 > /dev/null 2> "$out/probe-base-level2.log"

for variant in base hesse-analytical-calls; do
    compile "$variant" hesse-calls "hesse-calls-$variant"
    for batch in 0 1; do
        "$out/hesse-calls-$variant" "$batch" > "$out/hesse-calls-$variant-$batch.txt" 2> "$out/hesse-calls-$variant-$batch.log"
        if [[ $variant != base ]]; then
            cmp "$out/hesse-calls-base-$batch.txt" "$out/hesse-calls-$variant-$batch.txt"
        fi
        cat "$out/hesse-calls-$variant-$batch.log"
    done
done

for variant in base all-fixed-calls hesse-wrapper-status minos-last-status; do
    compile "$variant" wrapper-cases "wrapper-cases-$variant"
    "$out/wrapper-cases-$variant" > "$out/wrapper-cases-$variant.txt" 2> "$out/wrapper-cases-$variant.log"
    if [[ $variant != base ]]; then
        cmp "$out/wrapper-cases-base.txt" "$out/wrapper-cases-$variant.txt"
    fi
    printf '%s\n' "$variant"
    cat "$out/wrapper-cases-$variant.log"
done
