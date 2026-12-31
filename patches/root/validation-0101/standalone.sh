#!/usr/bin/env bash
# standalone.sh JOBS, in validate-0101/run
set -uo pipefail
export JOBS=$1; T=$PWD/..; V=$T/scripts/patches/root/validation-1231
new="minos-linear-profile minos-status-failed-calls hesse-wrapper-status hesse-call-budget call-counts merged-all"
[[ $(uname) == Linux ]] && export ASAN_OPTIONS=detect_leaks=0
for n in base $new; do echo "== $n"; bash "$V/check.sh" "$n" || echo "CHECK-FAILED $n $?"; done
unset ASAN_OPTIONS
if [[ $(uname) == Linux ]]; then
  for n in base $new; do bin/$n/Debug --gtest_brief=1 > logs/$n/leaks 2>&1 || true; done
  bash "$V/leak-control.sh" base ${new/ merged-all/}
fi
echo STANDALONE-DONE
num="minos-linear-profile minos-status-failed-calls hesse-call-budget call-counts merged-all"
python3 "$V/measure.py" base $num && python3 "$V/deltas.py" base $num
echo DELTAS-DONE
python3 "$V/measure.py" --follow base $num && python3 "$V/after.py" $num
echo AFTER-DONE
python3 "$V/precise.py" $num
echo PRECISE-DONE
for n in minos-linear-profile merged-all; do echo "-- levels $n"; uv run -q --no-project --with numpy --with scipy python "$V/profile_levels.py" --all "$n" 2>&1 | tail -60; done
echo NUMERICS-DONE
