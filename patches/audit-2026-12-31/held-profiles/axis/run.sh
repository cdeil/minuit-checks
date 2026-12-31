#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
builds="${1:-$HOME/data/minuit-checks/tasks/night-1231}"
count="${2:-16384}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
for variant in base axis-retry-two; do
    library="$builds/bin/$variant"
    for probe in heldout witness; do
        c++ -std=c++17 -O2 -Wall -Wextra -I"$library/inc" -I"$builds/base/math/mathcore/inc" \
            -I"$builds/base/core/foundation/inc" "$probe.cxx" "$library/lib/libMinuit2.a" \
            "$library/lib/libMinuit2Math.a" -o "$probe-$variant"
    done
    "./heldout-$variant" "$count" > "heldout-$variant.txt"
    "./witness-$variant" > "witness-$variant.txt"
    "./witness-$variant" 3.83 > "witness-larger-$variant.txt"
done
python3 summarize.py heldout-base.txt heldout-axis-retry-two.txt
