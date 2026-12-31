#!/usr/bin/env bash
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
export GRADIENT_RESULTS=${1:-"${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/gradients"}
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
py=${PYTHON:-python3}
mkdir -p "$GRADIENT_RESULTS"
"$py" -B "$src/strategy-witness.py" > "$GRADIENT_RESULTS/strategy.txt"
"$py" -B "$src/study.py"
"$py" -B "$src/summarize.py" > "$GRADIENT_RESULTS/summary.txt"
"$py" -B "$src/investigate.py" > "$GRADIENT_RESULTS/witnesses.txt"
