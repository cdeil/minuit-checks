#!/usr/bin/env bash
# Run from a scratch directory with a pristine source archive in base/, googletest in gtest/.
# The first invocation must be "check.sh base". Later invocations use patches/NAME.patch.
set -euo pipefail
name=${1:?variant}
[[ -f .minuit2-validation && -d base/math/minuit2 && -d gtest/googletest ]] || {
    echo 'Run from the scratch directory created by prepare.sh' >&2
    exit 2
}
[[ $name =~ ^[a-z0-9][a-z0-9-]*$ ]] || exit 2
jobs=${JOBS:-4}
mkdir -p work "logs/$name" "bin/$name"
w=$PWD/work
log=$PWD/logs/$name
bin=$PWD/bin/$name
if [[ ! -e gt/lib/libgtest_main.a ]]; then
   cmake -G Ninja -S gtest -B gt -DCMAKE_BUILD_TYPE=Release -DBUILD_GMOCK=OFF > "$log/gt.log"
   cmake --build gt -j "$jobs" >> "$log/gt.log"
fi
# GoogleTest and the test binary instantiate some of the same STL templates.
# A mixture of ASan and ordinary libc++ annotations can fail at registration.
if [[ ! -e gt-asan/lib/libgtest_main.a ]]; then
   cmake -G Ninja -S gtest -B gt-asan -DCMAKE_BUILD_TYPE=Debug -DBUILD_GMOCK=OFF \
       -DCMAKE_CXX_FLAGS="-fsanitize=address -fno-omit-frame-pointer" > "$log/gt-asan.log"
   cmake --build gt-asan -j "$jobs" >> "$log/gt-asan.log"
fi
# Only update changed files. rsync -t would restore old git timestamps.
rsync -rc --delete base/ work/
if [[ $name != base ]]; then
   (cd work && git apply --whitespace=error -) < "patches/$name.patch"
fi
compile() {
    local src=$1 b=$2 inc=$3 out=$4; shift 4
    local tests=gt
    if [[ $b == Debug ]]; then tests=gt-asan; fi
    c++ -std=c++17 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
        -I"$inc/math/minuit2/inc" -I"$inc/math/mathcore/inc" -I"$inc/core/foundation/inc" \
        -Igtest/googletest/include -Wall -Wextra -Werror=dangling-else "$@" "$src" \
        "$b"/lib/libMinuit2{,Math}.a "$tests"/lib/libgtest{_main,}.a -pthread -o "$out"
}
testsrc=$w/math/minuit2/test/testMinuit2.cxx
if [[ $name != base ]]; then
    if compile "$testsrc" bin/base base "$bin/before" -O2 > "$log/link-before" 2>&1; then
        if "$bin/before" --gtest_brief=1 > "$log/before" 2>&1; then
            echo 'No failure on baseline. This test does not distinguish the builds.'
        else
            echo "Baseline regression exit status $?"
            grep -E 'FAILED|Failure' "$log/before" | tail -6 || true
        fi
    else
        echo 'Baseline compilation failed, inspect link-before'
    fi
fi
for cfg in Release Debug; do
    flags=(-DNDEBUG)
    opts=(-O2)
    if [[ $cfg == Debug ]]; then
        flags=(-fsanitize=address -fno-omit-frame-pointer)
        opts=(-g)
    fi
    cmake -S "$w/math/minuit2" -B "$cfg" -G Ninja -DCMAKE_BUILD_TYPE="$cfg" -DBUILD_TESTING=ON \
        -DCMAKE_CXX_FLAGS="${flags[*]}" > "$log/$cfg.build" 2>&1
    cmake --build "$cfg" --parallel "$jobs" >> "$log/$cfg.build" 2>&1
    if [[ $cfg == Release ]]; then
        ctest --test-dir Release -j "$jobs" --output-on-failure > "$log/ctest" 2>&1
        tail -3 "$log/ctest"
        mkdir -p "$bin/lib"
        cp Release/lib/libMinuit2{,Math}.a "$bin/lib/"
        mkdir -p "$bin/inc"
        rsync -rc --delete "$w/math/minuit2/inc/" "$bin/inc/"
    fi
    compile "$testsrc" "$cfg" "$w" "$bin/$cfg" "${opts[@]}" "${flags[@]}" > "$log/$cfg.compile" 2>&1
    "$bin/$cfg" --gtest_brief=1 > "$log/$cfg.test" 2>&1
    tail -2 "$log/$cfg.test"
done
