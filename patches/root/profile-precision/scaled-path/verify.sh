#!/usr/bin/env bash
# Independent references for every baseline and newly valid side.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
work=${1:-"${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/scaled-path"}
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
py=$("${PYTHON:-python3}" -B -c 'import sys; print(sys.executable)')
cd "$work/scores"
"$py" -B "$src/audit_profiles.py" likelihood-{base,scaled-stop}.jsonl \
    --workers "${JOBS:-2}" --output details.json >independent.txt
"$py" -B "$src/precision_checks.py" likelihood-{base,scaled-stop}.jsonl details.json \
    "$src/../../../audit-2026-12-30/probes/minos-precision-float32.py" \
    "$src/likeness.py" >precision.txt
cat pairs.txt
