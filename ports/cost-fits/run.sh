#!/usr/bin/env bash
set -euo pipefail

task_parent=${COST_FIT_SCRATCH:-"${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/paired-costs-1231"}
mkdir -p "$task_parent"
scratch=$(mktemp -d "$task_parent/replay.XXXXXXXX")
trap 'rm -rf "$scratch"' EXIT
here=$(cd "$(dirname "$0")" && pwd)
python=${COST_FIT_PYTHON:-python3}
julia=${COST_FIT_JULIA:-julia}
project=${COST_FIT_JULIA_PROJECT:?Set COST_FIT_JULIA_PROJECT to the pinned Julia environment}
export JULIA_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_DISABLE_JIT=1
"$python" -B "$here/check.py" fixtures > "$scratch/cases.tsv"
"$julia" --startup-file=no --project="$project" "$here/fit.jl" "$scratch/cases.tsv" > "$scratch/julia.tsv"
"$python" -B "$here/check.py" check "$scratch/julia.tsv"
"$julia" --startup-file=no --project="$project" "$here/precision.jl" > "$scratch/precision.tsv"
printf '\n'
"$python" -B "$here/precision.py" "$scratch/precision.tsv"
package=$("$python" -B -c 'from pathlib import Path; import iminuit; print(Path(iminuit.__file__).parent)')
mkdir -p "$scratch/candidate/src"
cp -R "$package" "$scratch/candidate/src/iminuit"
git -C "$scratch/candidate" apply --include=src/iminuit/cost.py \
    "$here/../../patches/iminuit/dec31/poisson-deviance-scale.patch"
PYTHONPATH="$scratch/candidate/src${PYTHONPATH:+:$PYTHONPATH}" \
    "$python" -B "$here/precision.py" --candidate
