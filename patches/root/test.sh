#!/usr/bin/env bash
# Build the standalone Minuit2 tests and the two ROOT test files they omit.
set -euo pipefail
root=${1:?Usage: test.sh /path/to/root [file.patch ...]}
shift
base=13fa4754e611b6dafe036acd253b5e841ea5b4d2
jobs=${JOBS:-4}
tasks="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks"
mkdir -p "$tasks"
work=$(mktemp -d "$tasks/root-test.XXXXXXXX")
trap 'rm -r "$work"' EXIT
if [[ $root == - ]]; then
    tar -xf - -C "$work"
else
    git -C "$root" archive "$base" math/minuit2 math/mathcore/{inc,src} core/foundation/inc LICENSE LGPL2_1.txt |
        tar -xf - -C "$work"
fi
for change in "$@"; do
    echo "Applying $change"
    (cd "$work" && git apply --whitespace=error-all -) <"$change"
done
# Same source and digest as builtins/gtest/CMakeLists.txt in this ROOT revision.
if [[ -n ${GTEST_ARCHIVE:-} ]]; then
    cp "$GTEST_ARCHIVE" "$work/gtest.tar.gz"
else
    curl -fsSL --retry 2 -o "$work/gtest.tar.gz" \
      https://github.com/google/googletest/releases/download/v1.17.0/googletest-1.17.0.tar.gz
fi
cd "$work"
echo '65fab701d9829d38cb77c14acdc431d2108bfdbf8979e40eb8ae567edf10b27c  gtest.tar.gz' | shasum -a 256 -c -
mkdir gtest
tar -xzf gtest.tar.gz --strip-components=1 -C gtest
config=${BUILD_TYPE:-Release}
cmake -S gtest -B gtest-build -DCMAKE_BUILD_TYPE="$config" -DBUILD_GMOCK=OFF
cmake --build gtest-build --parallel "$jobs"
cmake -S math/minuit2 -B build -DCMAKE_BUILD_TYPE="$config" -DBUILD_TESTING=ON
cmake --build build --parallel "$jobs"
ctest --test-dir build --output-on-failure
for name in testCovariance testMinuit2; do
    "${CXX:-c++}" -std=c++17 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
        -Imath/minuit2/inc -Imath/mathcore/inc -Icore/foundation/inc -Igtest/googletest/include \
        "math/minuit2/test/$name.cxx" build/lib/libMinuit2{,Math}.a \
        gtest-build/lib/libgtest{_main,}.a -pthread -o "$name"
    "./$name"
done
