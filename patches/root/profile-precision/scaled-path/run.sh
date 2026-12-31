#!/usr/bin/env bash
# Keep all build products and input/output panels outside the source checkout.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
export MINUIT_RESEARCH=$(cd "$src/.." && pwd)
work=${1:-"${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/scaled-path"}
mkdir -p "$work"
work=$(cd "$work" && pwd)
export MINUIT_BASE="$work/standalone"
export PYTHON=$("${PYTHON:-python3}" -B -c 'import sys; print(sys.executable)')
cp "$src"/*.py "$src"/*.cxx "$src"/*.hxx "$src"/{bootstrap,build,replay,audit_counts}.sh "$work/"
cd "$work"
bash bootstrap.sh >build.log 2>&1
bash replay.sh scores
if [[ ${SKIP_PYTHON:-0} == 0 ]]; then
    bash audit_counts.sh >scores/counters.txt
    cat scores/pairs.txt
fi
