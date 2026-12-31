#!/usr/bin/env bash
# Requires the full 2,000-seed likelihood replay in ../run.sh.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
export MINUIT_RESEARCH=$(cd "$src/../.." && pwd)
work=${1:-"${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/scaled-path"}
export MINUIT_SCALED_PATH=$(cd "$work" && pwd)
py=$("${PYTHON:-python3}" -B -c 'import sys; print(sys.executable)')
export PYTHON="$py" PYTHONDONTWRITEBYTECODE=1
cd "$MINUIT_SCALED_PATH"
mkdir -p witness
cp "$src"/*.py "$src"/*.hxx "$src"/*.inc "$src"/{build,reproduce,holdout}.sh witness/
cp MnMinos.trial.cxx trialmodule.cxx continuation.hxx likeness.py "$MINUIT_RESEARCH/oblique-wells.cxx" witness/
cd witness
bash reproduce.sh | tee scores.txt
