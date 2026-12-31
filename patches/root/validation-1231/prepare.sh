#!/usr/bin/env bash
# Populate a fresh directory, without modifying an existing source checkout.
set -euo pipefail
root=${1:?Usage: prepare.sh ROOT_SOURCE [SCRATCH]}
out=${2:-${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/minuit2-validation}
ref=5a24534344ecfc010308504c07caa97495aa58d6
git -C "$root" cat-file -e "$ref^{commit}"
mkdir -p "$(dirname "$out")"
mkdir "$out"
mkdir "$out"/{base,gtest,patches}
# Include the adjoining files that can occur in an integrated test patch.
# The standalone build still compiles only the Minuit2 package.
git -C "$root" archive "$ref" math/minuit2 math/mathcore/{inc,src} core/foundation/inc LICENSE LGPL2_1.txt \
    README/ReleaseNotes/v644/index.md hist/hist/test/test_TFractionFitter.cxx \
    math/mathcore/test/{testFitter,testGradient,testGradientFitting}.cxx \
    roofit/roofitcore/{inc/RooMinimizer.h,src/RooMinimizer.cxx,test/testRooMinimizer.cxx} \
    roofit/roofitcore/src/TestStatistics/LikelihoodGradientJob.{cxx,h} \
    roofit/roofitcore/test/TestStatistics/testLikelihoodGradientJob.cxx \
    roofit/roostats/test/testAsymptoticCalculator.cxx |
    tar -xf - -C "$out/base"
if [[ -n ${GTEST_ARCHIVE:-} ]]; then
    cp "$GTEST_ARCHIVE" "$out/gtest.tgz"
else
    curl -fsSL --retry 2 -o "$out/gtest.tgz" \
      https://github.com/google/googletest/releases/download/v1.17.0/googletest-1.17.0.tar.gz
fi
cd "$out"
echo '65fab701d9829d38cb77c14acdc431d2108bfdbf8979e40eb8ae567edf10b27c  gtest.tgz' | shasum -a 256 -c -
tar -xzf gtest.tgz --strip-components=1 -C gtest
touch .minuit2-validation
