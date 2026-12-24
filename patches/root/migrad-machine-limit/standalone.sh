#!/usr/bin/env bash
# Build standalone Minuit2 from a git ref of the ROOT checkout and run its unit tests.
# Usage: standalone.sh <ref> <name> [gtest filter]   (BUILD_TYPE=Release|Debug, SAN=1 for the address sanitizer,
# CTEST=1 for the CTests, PATCH="a.patch b.patch" to apply patches to the sources, TASK_DIR for another build directory,
# EXTRA_FLAGS for further compiler flags)
set -euo pipefail
ref=${1:?ref}; name=${2:?name}; filter=${3:-*}
root=$HOME/code/oss/root
here=${TASK_DIR:-$HOME/data/root/tasks/machine-limit}
config=${BUILD_TYPE:-Release}
flags="${EXTRA_FLAGS:-}"
[[ -n ${SAN:-} ]] && flags="$flags -fsanitize=address -fno-omit-frame-pointer"
work=$here/$name-$config${SAN:+-asan}
if [[ ! -d $here/gtest-build ]]; then
    mkdir -p $here/gtest && tar -xzf $HOME/data/minuit-checks/gtest-1.17.0.tar.gz --strip-components=1 -C $here/gtest
    cmake -S $here/gtest -B $here/gtest-build -DCMAKE_BUILD_TYPE=Release -DBUILD_GMOCK=OFF >/dev/null
    cmake --build $here/gtest-build --parallel 8 >/dev/null
fi
rm -rf "$work/src" && mkdir -p "$work/src"
git -C "$root" archive "$ref" math/minuit2 math/mathcore/inc math/mathcore/src core/foundation/inc LICENSE LGPL2_1.txt | tar -xf - -C "$work/src"
for f in ${PATCH:-}; do patch -s -p1 -d "$work/src" < "$f"; done
# git archive gives every file the date of its commit. Without this, a build directory that is used again for
# another ref keeps objects that look newer than the new sources, and the tests run against the old library.
find "$work/src" -type f -exec touch {} +
cd "$work"
cmake -S src/math/minuit2 -B build -DCMAKE_BUILD_TYPE="$config" -DBUILD_TESTING=ON -DCMAKE_CXX_FLAGS="$flags" >/dev/null
cmake --build build --parallel 8 2>&1 | grep -E "error|warning: unused|Error" | head -20 || true
if [[ ${CTEST:-} ]]; then ctest --test-dir build 2>&1 | tail -3; fi
for t in testMinuit2 ${EXTRA_TESTS:-}; do
    c++ -std=c++17 ${config:+$( [[ $config == Debug ]] && echo -g || echo -O2 )} $flags -Wall -Wextra -Werror=dangling-else \
        -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
        -Isrc/math/minuit2/inc -Isrc/math/mathcore/inc -Isrc/core/foundation/inc -I$here/gtest/googletest/include \
        "src/math/minuit2/test/$t.cxx" build/lib/libMinuit2{,Math}.a \
        $here/gtest-build/lib/libgtest{_main,}.a -pthread -o "$t"
    "./$t" --gtest_filter="$filter" --gtest_brief=1 2>&1 | tail -${TAIL:-12}
done
