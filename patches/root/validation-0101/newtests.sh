#!/usr/bin/env bash
# newtests.sh NAME PATCH [build]: run the tests that PATCH adds, one by one, in the current full build.
set -uo pipefail
name=$1; patch=$2
if [[ ${3:-} == build ]]; then
  cmake --build build --parallel "${JOBS:-6}" --target testMinuit2 testFitter testRooMinimizer > "$name.newtests-build" 2>&1 || { echo "$name BUILD-FAILED"; exit 1; }
fi
: > "$name.newtests"
grep -oE '^\+TEST\(([A-Za-z0-9_]+), ([A-Za-z0-9_]+)\)' "patches/$patch.patch" | sed -E 's/.*\(([A-Za-z0-9_]+), ([A-Za-z0-9_]+)\)/\1.\2/' | sort | while read -r t; do
  case $t in RooMinimizer.*) d=roofit/roofitcore/test/testRooMinimizer;; UnBinData.*) d=math/mathcore/test/testFitter;; *) d=math/minuit2/test/testMinuit2;; esac
  echo "##### $t" >> "$name.newtests"
  ( cd "build/$(dirname "$d")" && ROOTSYS=$PWD/../../.. "./$(basename "$d")" --gtest_filter="$t" ) >> "$name.newtests" 2>&1
  rc=$?
  n=$(sed -n "/##### $t/,\$p" "$name.newtests" | grep -cE '^\[==========\] 1 test from .* ran')
  echo "$name $t rc=$rc ran=$n"
done
