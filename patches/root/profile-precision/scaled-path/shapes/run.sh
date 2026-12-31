#!/usr/bin/env bash
# Run after the standalone parent and contour extensions are built.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
d=${1:-"${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/scaled-path"}
export MINUIT_SCALED_PATH=$(cd "$d" && pwd)
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
py=${PYTHON:-python3}
out=$MINUIT_SCALED_PATH/shapes
mkdir -p "$out"
"$py" -B "$src/panel.py" --split grid --events 15 --model binomial-sinh \
    --counts 2 3 1 --start-index 2 > "$out/witness.json"
"$py" -B "$src/panel.py" > "$out/results.json"
"$py" -B "$src/panel.py" --retry-parent > "$out/retry-results.json"
"$py" -B "$src/panel.py" --ablation > "$out/ablation-results.json"
"$py" -B "$src/verify.py" "$out/results.json" > "$out/verification.json"
"$py" -B "$src/centered.py" > "$out/centered.json"
"$py" -B "$src/summary.py" "$out"
