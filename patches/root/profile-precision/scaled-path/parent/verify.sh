#!/usr/bin/env bash
# Independent profile solves and an unused second block of seeds.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
export MINUIT_RESEARCH=$(cd "$src/../.." && pwd)
work=${1:-"${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/scaled-path"}
export MINUIT_SCALED_PATH=$(cd "$work" && pwd)
py=$("${PYTHON:-python3}" -B -c 'import sys; print(sys.executable)')
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
unset MINUIT_CONTOUR_TRIAL_CAP MINUIT_CONTOUR_TRACE MINUIT_CONTINUATION_LOG
cd "$MINUIT_SCALED_PATH"
cp "$src/replay.py" parent/
mkdir -p holdout/{parent,scores}
MINUIT_CONTINUATION_MODE=base "$py" -B likeness.py --first 2000 --count 2000 --contours \
    > holdout/scores/likelihood-base.jsonl
MINUIT_CONTINUATION_MODE=scaled-stop MINUIT_CONTOUR_MODE=checked "$py" -B parent/replay.py \
    model-calibrated --first 2000 --count 2000 > holdout/parent/model-calibrated-checked.jsonl
for root in . holdout; do
    "$py" -B "$src/independent.py" "$root" --workers "${JOBS:-2}" > "$root/parent/independent.json"
    "$py" -B parent/score_covariance.py "$root/parent/model-calibrated-checked.jsonl" \
        > "$root/parent/covariance.json"
done
for root in . holdout; do
    first=0
    if [[ $root == holdout ]]; then first=2000; fi
    MINUIT_CONTINUATION_MODE=scaled-stop MINUIT_CONTOUR_MODE=checked "$py" -B parent/replay.py \
        model-calibrated --double --first "$first" --count 2000 | "$py" -B "$src/default.py" "$root"
done
