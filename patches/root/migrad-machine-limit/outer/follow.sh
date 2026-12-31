#!/usr/bin/env bash
# Check the independently built libraries against the source overlays, then run MINOS.
set -euo pipefail
s=$(cd "$(dirname "$0")" && pwd)
validation=$(cd "${1:?Usage: follow.sh VALIDATION_DIR OUTPUT_DIR}" && pwd)
out=$(cd "${2:?Directory created by run.sh}" && pwd)
v=$s/../../validation-1231
q=$s/../../profile-precision
cd "$validation"
for name in base edm-machine-limit outer-machine-limit; do
    bash "$v/probe.sh" "$name" "$s/challenge.cxx" "$out/check-$name"
    bash "$v/probe.sh" "$name" "$q/valley-random.cxx" "$out/valley-$name"
    expect=retry
    if [[ $name == base ]]; then expect=base; fi
    for strategy in 1 2; do
        for mode in 0 1 2; do
            "$out/check-$name" 12000 "$strategy" "$mode" 2219 |
                cmp - "$out/challenge-$expect-$strategy-$mode.tsv"
        done
    done
    "$out/valley-$name" 60000 > "$out/random-$name.log"
done
cd "$out"
python3 -B "$q/check-random.py" edm-machine-limit outer-machine-limit
