#!/usr/bin/env bash
# Replay prepared bindings in place. Save every result outside the build tree.
set -euo pipefail
build=${1:?Usage: run.sh BUILD_DIR OUTPUT_DIR}
out=${2:?Usage: run.sh BUILD_DIR OUTPUT_DIR}
q=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$out/default" "$out/direct"
out=$(cd "$out" && pwd)
cd "$build"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
export MKL_NUM_THREADS=1 BLIS_NUM_THREADS=1
env/bin/python -B -m unittest discover -s "$q" -p test_oracle.py
for variant in base pre guarded two-starts failed-point; do
    export PYTHONPATH=$PWD/$variant
    for mode in default direct; do
        prefix=$out/$mode/$variant
        env/bin/python -B "$q/probe.py" "$variant" "$prefix.json" --parent "$mode" > "$prefix.log" 2>&1 || {
            tail -15 "$prefix.log" >&2
            exit 1
        }
    done
    env/bin/python -B "$q/two_bin.py" "$variant" > "$out/two-bin-$variant.log" 2>&1
done
for mode in default direct; do
    echo "$mode"
    env/bin/python -B "$q/summarize.py" "$out/$mode"
done
