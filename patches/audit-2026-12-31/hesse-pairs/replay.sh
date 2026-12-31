#!/usr/bin/env bash
# Run from the source checkout after building the unmodified standalone library.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
export MINUIT_BASE=$(cd "${1:?Supply the standalone build directory}" && pwd)
export PYTHON=$("${PYTHON:-python3}" -B -c 'import sys; print(sys.executable)')
export VALIDATION_SCRIPTS=${VALIDATION_SCRIPTS:-"$src/../../root/validation-1231"}
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
work="$MINUIT_BASE/hesse-pairs"
mkdir -p "$work/scalar"
cp "$src"/*.py "$src"/*.cxx "$src"/{run,build}.sh "$work/"
cp "$src"/scalar/*.{sh,cxx,py} "$work/scalar/"
cd "$work"
bash run.sh sweep
bash scalar/run.sh > scalar-results.txt
cat scalar-results.txt
if [[ ${FOLLOWUP:-0} == 1 ]]; then
    bash scalar/normal.sh mild adapt shrinklarge > followups.txt
    cat followups.txt
fi
