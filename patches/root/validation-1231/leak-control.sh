#!/usr/bin/env bash
# Rerun a topic with only the matrix assignment fix added. Keep both original logs.
set -euo pipefail
[[ -f .minuit2-validation && -d base/math/minuit2 && -f gt-asan/lib/libgtest_main.a ]] || {
    echo 'Build the standalone baseline in this scratch directory first' >&2
    exit 2
}
(( $# > 0 )) || { echo 'Usage: leak-control.sh base VARIANT...' >&2; exit 2; }
q=$(cd "$(dirname "$0")" && pwd)
change=$q/../../audit-2026-12-31/matrix-move-storage.patch
work=$PWD/leak-control
mkdir -p "$work"
if [[ ! -f $work/.owned ]]; then
    [[ -z $(ls -A "$work") ]] || { echo 'Use a fresh scratch directory' >&2; exit 2; }
    touch "$work/.owned"
fi
mkdir -p "$work/source"
tmp=$(mktemp -d "$work/tmp.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
src=$work/source
flags=(-fsanitize=address -fno-omit-frame-pointer)
for name in "$@"; do
    [[ $name =~ ^[a-z0-9][a-z0-9-]*$ ]] || exit 2
    rsync -rc --delete base/ "$tmp/"
    if [[ $name != base ]]; then
        (cd "$tmp" && git apply --whitespace=error -) <"patches/$name.patch"
    fi
    if [[ $name != matrix-move-storage ]]; then
        (cd "$tmp" && git apply --whitespace=error --include=math/minuit2/inc/Minuit2/MnMatrix.h -) <"$change"
    fi
    rsync -rc --delete "$tmp/" "$src/"
    log=$work/$name
    cmake -S "$src/math/minuit2" -B "$work/build" -G Ninja -DCMAKE_BUILD_TYPE=Debug \
        -DBUILD_TESTING=ON -DCMAKE_CXX_FLAGS="${flags[*]}" > "$log.build" 2>&1
    cmake --build "$work/build" --target Minuit2 --parallel "${JOBS:-3}" >> "$log.build" 2>&1
    c++ -std=c++17 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
        -I"$src/math/minuit2/inc" -I"$src/math/mathcore/inc" -I"$src/core/foundation/inc" \
        -Igtest/googletest/include -Wall -Wextra -Werror=dangling-else -g "${flags[@]}" \
        "$src/math/minuit2/test/testMinuit2.cxx" "$work/build"/lib/libMinuit2{,Math}.a \
        gt-asan/lib/libgtest{_main,}.a -pthread -o "$work/unit" > "$log.compile" 2>&1
    env -u ASAN_OPTIONS -u LSAN_OPTIONS "$work/unit" --gtest_brief=1 > "$log.test" 2>&1
    printf '%s ' "$name"
    tail -1 "$log.test"
done
