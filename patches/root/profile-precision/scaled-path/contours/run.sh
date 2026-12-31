#!/usr/bin/env bash
# Run after ../run.sh using the same scratch directory and Python.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
export MINUIT_RESEARCH=$(cd "$src/../.." && pwd)
work=${1:-"${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/scaled-path"}
export MINUIT_SCALED_PATH=$(cd "$work" && pwd)
export MINUIT_BASE="$MINUIT_SCALED_PATH/standalone"
py=$("${PYTHON:-python3}" -B -c 'import sys; print(sys.executable)')
unset MINUIT_CONTINUATION_MODE MINUIT_CONTOUR_MODE MINUIT_CONTOUR_TRIAL_CAP MINUIT_CONTOUR_TRACE
export PYTHON="$py" OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
cd "$MINUIT_SCALED_PATH"
mkdir -p contours/results
cp "$src"/*.py "$src"/*.cxx "$src"/*.hxx "$src"/{build,build-smooth,panels}.sh contours/
cd contours
bash build.sh
bash build-smooth.sh
for mode in scaled-stop chord-fast prefer checked checked-refit; do
    echo "Running $mode"
    bash panels.sh published "$mode" > "results/published-$mode.jsonl"
    bash panels.sh smooth "$mode" > "results/smooth-$mode.csv"
    bash panels.sh nearby "$mode" > "results/nearby-$mode.jsonl"
    if [[ $mode == scaled-stop || $mode == checked ]]; then
        bash panels.sh wells "$mode" > "results/wells-compact-$mode.jsonl"
    fi
    if [[ $mode != scaled-stop ]]; then
        "$py" -B score.py results/published-{scaled-stop,"$mode"}.jsonl --double-reference > "results/score-$mode.txt"
        "$py" -B smooth-score.py results/smooth-{scaled-stop,"$mode"}.csv > "results/smooth-$mode.txt"
        PYTHONPATH="$PWD:$MINUIT_SCALED_PATH" "$py" -B -c 'from nearby_contours import main; main()' \
            --compare results/nearby-{scaled-stop,"$mode"}.jsonl > "results/nearby-$mode.txt"
    fi
done
"$py" -B crosscheck.py results/published-checked-refit.jsonl > results/crosscheck.txt
"$py" -B wells.py --compare results/wells-compact-{scaled-stop,checked}.jsonl > results/wells.txt
export MINUIT_CONTINUATION_MODE=scaled-stop
"$py" -B replay.py --precisions float > results/budget-baseline.jsonl
for cap in 0 25 75 250 740; do
    MINUIT_CONTOUR_MODE=checked-refit MINUIT_CONTOUR_TRIAL_CAP=$cap MINUIT_CONTOUR_TRACE=1 \
        "$py" -B replay.py --precisions float > "results/budget-$cap.jsonl" 2> "results/budget-$cap.trace"
    "$py" -B budget.py results/budget-baseline.jsonl "results/budget-$cap.jsonl" \
        "results/budget-$cap.trace" "$cap" > "results/budget-$cap.txt"
done
cat results/score-checked-refit.txt results/wells.txt
