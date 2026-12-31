#!/usr/bin/env bash
# Run in a validation-1231 scratch directory after building base and each variant.
set -euo pipefail
q=$(cd "$(dirname "$0")" && pwd)
probe=$q/../validation-1231/probe.sh
out=${OUT:-wells}
mkdir -p "$out"
if (( $# == 0 )); then echo 'Usage: wells.sh VARIANT...' >&2; exit 2; fi
seeds=(949 193 257 1049 27183)
options=()
if [[ ${QUICK:-0} == 1 ]]; then
    seeds=(949)
    options=(--quick)
fi
for name in base "$@"; do
    bash "$probe" "$name" "$q/alternative/remote-well.cxx" "$out/$name-small"
    echo "$name"
    "$out/$name-small"
    "$out/$name-small" double
    "$out/$name-small" float stiff
    "$out/$name-small" double stiff
    bash "$probe" "$name" "$q/oblique-wells.cxx" "$out/$name"
    for seed in "${seeds[@]}"; do
        size=45000
        if [[ $seed == 949 ]]; then size=30000; fi
        if [[ $name == base ]]; then
            "$out/$name" 0 "$size" "$seed" > "$out/double-$seed.txt"
        fi
        "$out/$name" 1 "$size" "$seed" > "$out/$name-$seed.txt"
    done
done
python3 "$q/check_wells.py" "$out" "$@" ${options[@]+"${options[@]}"}
