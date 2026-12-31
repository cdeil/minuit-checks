#!/usr/bin/env bash
# Replay the primary and held-out comparisons outside the checkout.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
d=${1:-"${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/scaled-path"}
export MINUIT_SCALED_PATH=$(cd "$d" && pwd)
export PYTHON=$("${PYTHON:-python3}" -B -c 'import sys; print(sys.executable)')
export MINUIT_RESEARCH=$(cd "$src/../.." && pwd)
export PYTHONPATH="$MINUIT_SCALED_PATH:$MINUIT_RESEARCH/scaled-path/parent"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export MINUIT_CONTINUATION_MODE=scaled-stop MINUIT_CONTOUR_MODE=checked
unset MINUIT_CONTOUR_TRIAL_CAP MINUIT_CONTOUR_TRACE MINUIT_CONTINUATION_LOG
dir="$MINUIT_SCALED_PATH/native"
mkdir -p "$dir"
cp "$src"/*.py "$src"/*.hxx "$src/build.sh" "$dir/"
cd "$dir"
bash build.sh

replay() {
    local label=$1
    local mode=$2
    shift 2
    "$PYTHON" -B replay.py "$mode" "$@" > "$label.jsonl"
}

score() {
    local label=$1
    shift
    "$PYTHON" -B score.py "$label.jsonl" --fast-profile "$@" > "$label-score.json"
}

replay baseline-controls 0.1,0,0,0,0 --controls --count 100
for trial in native-cube native-fixed native-resolved native-bounded restart-simple \
    restart-rich restart-hesse restart-hessewide restart-marginal restart-marginalwide; do
    echo "$trial"
    case "$trial" in
      native-cube) mode=0.03,-1,0,0,0 ;;
      native-fixed) mode=0.03,0.2,0,0,0 ;;
      native-resolved) mode=0.03,0.2,0,0,0,1 ;;
      native-bounded) mode=0.015,0.3,1,3,0,3 ;;
      restart-simple) mode=0.03,0.2,0,0,0,3,2 ;;
      restart-rich) mode=0.015,0.3,1,0,0,3,2 ;;
      restart-hesse) mode=0.03,0.2,0,4,0,3,2 ;;
      restart-hessewide) mode=0.03,0.2,0,5,0,3,2 ;;
      restart-marginal) mode=0.03,0.2,0,6,0,3,2 ;;
      restart-marginalwide) mode=0.03,0.2,0,7,0,3,2 ;;
    esac
    replay "$trial-2000" "$mode"
    "$PYTHON" -B score.py "$trial-2000.jsonl" --fast-profile > "$trial-score.json"
    if [[ "$trial" != native-fixed && "$trial" != native-cube ]]; then
        replay "$trial-holdout" "$mode" --first 2000
        score "$trial-holdout" --holdout
        replay "$trial-controls" "$mode" --controls --count 100
        "$PYTHON" -B score_controls.py "$trial-controls.jsonl" > "$trial-control-score.json"
    fi
done
"$PYTHON" -B hidden.py > hidden-score.json
