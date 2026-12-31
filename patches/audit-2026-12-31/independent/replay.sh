#!/usr/bin/env bash
# Run in a validation-1231 scratch directory prepared with check.sh.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
scripts=$here/../../root/validation-1231
export MINUIT_CHECKS_BUILDS=$PWD
export MINUIT_CHECKS_SCRATCH=${MINUIT_CHECKS_SCRATCH:-"$PWD/independent"}
d=$MINUIT_CHECKS_SCRATCH

bash "$here/run.sh" state base seed-edm edm-status hesse-edm-goal hesse-call-budget \
    minos-needs-covariance minos-covariance fixed-limit-value nan-edm-calls \
    parameter-scan-calls edm-goal-info hesse-goal
bash "$here/run.sh" contours base contour-2d contour-border-calls
f=math/minuit2/src/VariableMetricBuilder.cxx
mkdir -p "$d/counts/$(dirname "$f")"
cp "base/$f" "$d/counts/$f"
(cd "$d/counts" && git apply --whitespace=error --include="$f" "$here/nan-edm-calls.patch")
bash "$scripts/probe.sh" contour-border-calls "$here/contours.cxx" "$d/both-counters" "$d/counts/$f"
"$d/both-counters" > "$d/contours-both-counters.tsv"
python3 "$here/score.py" "$d"
