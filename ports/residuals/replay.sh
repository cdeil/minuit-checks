#!/usr/bin/env bash
set -euo pipefail

here=$(cd -- "$(dirname -- "$0")" && pwd)
out=${1:-${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/residuals-1231}
python=${PYTHON:-python3}

export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
"$here/build.sh" "$out"
"$python" -B "$here/test_residuals.py"
for run in 1 2; do
    "$python" -B "$here/run.py" --native-dir "$out" --output "$out/fits-$run.jsonl"
    "$python" -B "$here/profiles.py" --native-dir "$out" --output "$out/profiles-$run.jsonl"
    "$python" -B "$here/summarize.py" "$out/fits-$run.jsonl" "$out/profiles-$run.jsonl" > "$out/summary-$run.txt"
done
for name in fits profiles; do
    cmp "$out/$name-1.jsonl" "$out/$name-2.jsonl"
done
cmp "$out/summary-1.txt" "$out/summary-2.txt"
cat "$out/summary-1.txt"
