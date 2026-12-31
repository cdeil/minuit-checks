#!/usr/bin/env bash
# Run in a validation-1231 standalone replay directory.
set -euo pipefail
q=$(cd "$(dirname "$0")" && pwd)
probe=$q/../../root/validation-1231/probe.sh
out=${1:-scale-check}
mkdir -p "$out"
measure() {
    local problem=$1 label=$2 path
    path=$out/$problem-$label
    bash "$probe" "$label" "$q/$problem.cxx" "$path"
    "$path" > "$path.txt"
    wc -l "$path.txt"
}
for label in base eigen-units eigen-common-scale; do
    measure spectrum "$label"
    measure mixed "$label"
    measure block "$label"
done
for label in base large-error-def; do measure up "$label"; done
for label in base plot-bin-range; do measure axis "$label"; measure display "$label"; done
python3 "$q/compare.py" "$out"
