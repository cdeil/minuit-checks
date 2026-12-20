#!/usr/bin/env bash
# Build the public base and PR. Compare with the PR using just the narrow arithmetic.
set -euo pipefail
repo=${1:?Usage: run.sh /path/to/root [extra.patch ...]}
shift
here=$(cd "$(dirname "$0")" && pwd)
repo=$(git -C "$repo" rev-parse --show-toplevel)
checks="$here/../../../checks/minuit2-limits"
tasks="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks"
mkdir -p "$tasks"
work=$(mktemp -d "$tasks/compare-root.XXXXXXXX")
trap 'rm -r "$work"' EXIT
base=13fa4754e611b6dafe036acd253b5e841ea5b4d2
pr=69784e8243adead44187addc5d2a9c233203d022
file=math/minuit2/src/MnParameterTransformation.cxx
git -C "$repo" archive "$base" math/minuit2 math/mathcore/{inc,src} core/foundation/inc LICENSE LGPL2_1.txt | tar -xf - -C "$work"
cmake -S "$work/math/minuit2" -B "$work/build" -DBUILD_TESTING=OFF -DCMAKE_BUILD_TYPE=Release >&2
run_probe() (
    cd "$work"
    cmake --build build --parallel 4 --target Minuit2 >&2
    printf '\n%s\n' "$1"
    for src in "$here/probe.cpp" "$checks/hesse/stress.cpp" "$checks/../scaling/root.cpp"; do
        "${CXX:-c++}" -std=c++17 -O3 -DNDEBUG -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
            -Imath/minuit2/inc -Imath/mathcore/inc -Icore/foundation/inc \
            "$src" build/lib/libMinuit2{,Math}.a -o probe
        ./probe
    done
)
run_probe "Base $base"
git -C "$repo" diff "$base" "$pr" -- math/minuit2 | patch -d "$work" -p1 >&2
run_probe "PR $pr"
git -C "$repo" show "$base:$file" > "$work/$file"
patch -d "$work" -p1 < "$checks/narrow.diff" >&2
run_probe "PR with narrow arithmetic"
for change in "$@"; do
    patch -d "$work" -p1 < "$change" >&2
    run_probe "Plus $(basename "$change")"
done
