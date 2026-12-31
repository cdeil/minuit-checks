#!/usr/bin/env bash
# full.sh ROOT_SOURCE JOBS, in validate-0101/run
set -euo pipefail
root=$1; export JOBS=$2; T=$PWD/..; V=$T/scripts/patches/root/validation-1231
bash "$V/prepare-full.sh" "$root"; echo BASELINE-DONE
for n in minos-linear-profile minos-status-failed-calls hesse-wrapper-status hesse-call-budget call-counts weighted-one-dim roofit-minos-errors-rerun roofit-invalid-status-wall merged-all; do
  python3 "$V/full.py" --jobs "$JOBS" "$n" || echo "full.py $n exit $?"
  bash "$T/newtests.sh" "$n" "$n" || true
  [[ $n == weighted-one-dim ]] && bash "$T/assert.sh" "$n" || true
done
PYTHONPATH=$V python3 -c "import full; full.sync('tests-only')"
bash "$T/newtests.sh" tests-only tests-only build || true
bash "$T/assert.sh" tests-only || true
echo FULL-DONE
