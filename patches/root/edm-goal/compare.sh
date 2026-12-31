#!/usr/bin/env bash
# Run in a validation-1231 directory with baseline, field-only and status builds.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
scripts=$here/../validation-1231
out=$PWD/edm-comparison
mkdir -p "$out"
for name in base edm-goal-info hesse-goal; do
    flags=(-O2)
    if [[ $name == base ]]; then flags=(-DNO_GOAL); fi
    bash "$scripts/probe.sh" "$name" "$here/fits.cxx" "$out/fits-$name" "${flags[@]}"
    bash "$scripts/probe.sh" "$name" "$scripts/hesse-grid.cxx" "$out/grid-$name"
    "$out/grid-$name" > "$out/grid-$name.tsv"
    "$out/fits-$name" 1500 0 > "$out/fits-$name.txt"
    "$out/fits-$name" 300 1 > "$out/fits-$name-small.txt"
    if [[ $name != base ]]; then
        (cd "$out" && python3 "$scripts/hesse-grid.py" "$name")
        for suffix in "" "-small"; do
            log="$out/fits-$name$suffix.log"
            python3 "$here/fits.py" "$out/fits-$name$suffix.txt" "$out/fits-base$suffix.txt" > "$log"
            echo "$log"
            head -9 "$log"
        done
    fi
done
