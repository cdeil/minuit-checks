#!/usr/bin/env bash
# Build and run the paired probes on the standalone library from validation-1231.
set -euo pipefail
validation=$(cd "${1:?Usage: run.sh VALIDATION_DIR OUTPUT_DIR [FITS_PER_SHARD] [SEED]}" && pwd)
output=${2:?output directory}
fits=${3:-12000}
seed=${4:-2219}
scripts=$(cd -- "$(dirname -- "$0")" && pwd)
if [[ ! "$fits" =~ ^[1-9][0-9]*$ ]]; then
    echo "Expected a positive draw count" >&2
    exit 2
fi
mkdir -p "$output"
cd "$output"
python3 "$scripts/instrument.py" "$validation" .

build() {
    local source=$1 out=$2
    shift 2
    nice -n 10 "${CXX:-c++}" -std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes "$@" \
        -I"$validation/bin/base/inc" -I"$validation/base/math/mathcore/inc" -I"$validation/base/core/foundation/inc" \
        "$source" "$validation/bin/base/lib/libMinuit2.a" "$validation/bin/base/lib/libMinuit2Math.a" -pthread -o "$out"
}

build_variant() {
    local variant=$1 probe=$2
    case $variant in
        base) set -- ;;
        retry) set -- -Iinclude retry.cxx MnStrategy.cxx ;;
        verified) set -- -Iinclude guard.cxx MnStrategy.cxx ;;
        capped) set -- -Iinclude -DCAP=2.5 guard.cxx MnStrategy.cxx ;;
    esac
    build "$scripts/$probe.cxx" "$probe-$variant" "$@"
}

build geometry.cxx geometry
for power in 4 8 10 12; do
    nice -n 10 ./geometry 0 "$fits" "$power" exact > "geometry-$power.txt"
done

for variant in base retry verified capped; do
    build_variant "$variant" challenge
    build_variant "$variant" counterexample
    for strategy in 1 2; do
        for mode in 0 1 2; do
            nice -n 10 "./challenge-$variant" "$fits" "$strategy" "$mode" "$seed" > "challenge-$variant-$strategy-$mode.tsv"
        done
    done
    nice -n 10 "./counterexample-$variant" > "counterexample-$variant.tsv"
done
nice -n 10 ./counterexample-base -1 0 > counterexample-centered.tsv
nice -n 10 ./counterexample-base -1 50000 analytic > counterexample-analytic.tsv
