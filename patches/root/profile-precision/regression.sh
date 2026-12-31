#!/usr/bin/env bash
# Compile the numeric assertions alone against the original API.
set -euo pipefail
q=$(cd "$(dirname "$0")" && pwd)
[[ -f .minuit2-validation && -d bin/base/lib && -d gt/lib ]] || exit 2
testfile=math/minuit2/test/testMinuit2.cxx
mkdir -p numeric-test/math/minuit2/test
cp "base/$testfile" "numeric-test/$testfile"
(cd numeric-test && git apply --whitespace=error --include="$testfile" -) < "$q/experiments/guarded.patch"
grep -q 'UpperRefined' "numeric-test/$testfile"
sed '/EXPECT_TRUE(error.UpperRefined()/d' "numeric-test/$testfile" > numeric-test/without-getter.cxx
c++ -std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
    -Ibin/base/inc -Ibase/math/mathcore/inc -Ibase/core/foundation/inc -Igtest/googletest/include \
    numeric-test/without-getter.cxx bin/base/lib/libMinuit2{,Math}.a gt/lib/libgtest{_main,}.a \
    -pthread -o numeric-test/before
if numeric-test/before --gtest_filter=Minuit2.ProfileSinglePrecisionLikelihood > numeric-test/before.log 2>&1; then
    echo 'Unexpectedly passed on baseline' >&2
    exit 1
fi
grep -F 'Value of: error.IsValid()' numeric-test/before.log
grep -F 'FAILED' numeric-test/before.log
