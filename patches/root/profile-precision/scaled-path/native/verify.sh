#!/usr/bin/env bash
# After run.sh, check the selected variant against the original default records and independent roots.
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
cd "$MINUIT_SCALED_PATH/native"
for first in 0 2000; do
    tag=2000
    base="$MINUIT_SCALED_PATH"
    options=()
    if [[ $first == 2000 ]]; then
        tag=holdout
        base="$base/holdout"
        options=(--holdout)
    fi
    "$PYTHON" replay.py 0.03,0.2,0,5,0,3,2 --double --first "$first" |
        "$PYTHON" -c '
import json
import sys
n = 0
with open(sys.argv[1]) as rows:
    expected = (row for row in map(json.loads, rows) if not row[2])
    for before, after in zip(expected, map(json.loads, sys.stdin), strict=True):
        if json.dumps(before) != json.dumps(after[:-1]):
            raise ValueError(f"Different double result for {before[:3]}")
        n += 1
if n != 6000:
    raise ValueError(f"Expected 6000 rows, saw {n}")
print(n, "identical default-precision rows", flush=True)' "$base/scores/likelihood-base.jsonl"
    "$PYTHON" score.py "restart-hessewide-$tag.jsonl" --full-roots ${options[@]+"${options[@]}"} > "restart-hessewide-$tag-roots.json"
    echo "Independent roots for $tag"
done
