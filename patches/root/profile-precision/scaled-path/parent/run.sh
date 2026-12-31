#!/usr/bin/env bash
# Run after both the single-coordinate and contour replays.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
export MINUIT_RESEARCH=$(cd "$src/../.." && pwd)
work=${1:-"${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/scaled-path"}
export MINUIT_SCALED_PATH=$(cd "$work" && pwd)
py=$("${PYTHON:-python3}" -B -c 'import sys; print(sys.executable)')
export PYTHON="$py" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export MINUIT_CONTINUATION_MODE=scaled-stop
unset MINUIT_CONTOUR_MODE MINUIT_CONTOUR_TRIAL_CAP MINOS_OBJECT TRIAL_SOURCE
cd "$MINUIT_SCALED_PATH"
mkdir -p parent
cp "$src"/*.py "$src"/*.hxx "$src"/build.sh parent/
cd parent
score() {
    "$py" -B score.py "$1.jsonl" --levels > "$1-levels.json"
}
bash build.sh
for mode in none model-calibrated tight tightest simplex model model-migrad model-central; do
    echo "$mode"
    "$py" -B replay.py "$mode" > "$mode.jsonl"
    score "$mode"
done
"$py" -B score.py scaled-stop --levels > scaled-stop-levels.json
"$py" -B score_covariance.py model-calibrated.jsonl > model-calibrated-covariance.json
"$py" -B replay.py none --controls --count 100 > none-controls.jsonl
"$py" -B replay.py model-calibrated --controls --count 100 > model-calibrated-controls.jsonl
"$py" -B replay.py model-calibrated --controls --count 100 --budget 39 > model-calibrated-budget39.jsonl
"$py" -B score_controls.py none-controls.jsonl model-calibrated-controls.jsonl > controls.txt
"$py" -B score_controls.py none-controls.jsonl model-calibrated-budget39.jsonl > budget39.txt
"$py" -B hidden_center.py > hidden.json

# This translation unit already includes the scaled MINOS implementation.
MINOS_OBJECT="$MINUIT_SCALED_PATH/contours/replacements.o" bash build.sh
for mode in checked checked-refit; do
    for parent in none model-calibrated; do
        echo "$parent-$mode"
        MINUIT_CONTOUR_MODE="$mode" "$py" -B replay.py "$parent" > "$parent-$mode.jsonl"
        "$py" -B score.py "$parent-$mode.jsonl" --levels --contours "$mode" > "$parent-$mode-levels.json"
    done
done
