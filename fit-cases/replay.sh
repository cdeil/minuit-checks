#!/usr/bin/env bash
# Rebuild the complete single-machine table in scratch. Use the Python environment in README.md.
set -euo pipefail
out=${1:-${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/fit-cases}
mkdir -p "$out"
out=$(cd "$out" && pwd)
cd "$(dirname "$0")"
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m pytest -q -p no:cacheprovider
python run.py --output "$out/main.jsonl"
python run.py --cases 'rotated/*' 'units/*' 'banana/*' 'poisson/*' --seeds 7 17 73 123 --output "$out/heldout.jsonl"
python run.py --budget 1000 --output "$out/small.jsonl"
python run.py --budget 50000 --cases '*/100/*' 'minpack/*/100' --output "$out/large.jsonl"
for seed in {1..12}; do
    python run.py --seed "$seed" --policies starts --output "$out/starts-$seed.jsonl"
done
python summarize.py "$out" --csv "$out/results.csv" > "$out/results.md"
