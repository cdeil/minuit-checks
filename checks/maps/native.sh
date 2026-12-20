#!/usr/bin/env bash
# Compare two ROOT revisions and the narrow change with each transformation precision.
set -euo pipefail
repo=${1:?Usage: native.sh /path/to/root [output-directory]}
here=$(cd "$(dirname "$0")" && pwd)
study="$here/../../patches/root/two-sided"
if [[ ${BANDS:-0} == 1 ]]; then source "$study/band.sh"; fi
tasks="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks"
mkdir -p "$tasks"
work=$(mktemp -d "$tasks/precision-root.XXXXXXXX")
trap 'rm -r "$work"' EXIT
base=13fa4754e611b6dafe036acd253b5e841ea5b4d2
pr=69784e8243adead44187addc5d2a9c233203d022
out=${2:-$work}
mkdir -p "$out"
out=$(cd "$out" && pwd)
if [[ $repo == - ]]; then
    tar -xf - -C "$work"
else
    git -C "$repo" archive "$base" math/minuit2 math/mathcore/{inc,src} core/foundation/inc LICENSE LGPL2_1.txt | tar -xf - -C "$work"
    git -C "$repo" diff "$base" "$pr" -- math/minuit2 > "$work/pr.diff"
    cp "$here/../minuit2-limits/narrow.diff" "$work/"
    if [[ ${3:-} == --pack ]]; then
        COPYFILE_DISABLE=1 tar --no-xattrs -cf - -C "$work" .
        exit
    fi
fi
cd "$work"
file=math/minuit2/src/MnParameterTransformation.cxx
header=math/minuit2/inc/Minuit2/MnParameterTransformation.h
cp "$file" base.cxx
cp "$header" orig.h
cmaker=(cmake)
runner=(./probe)
output=probe
if [[ ${WASM:-0} == 1 ]]; then
    cmaker=(emcmake cmake)
    CXX=em++
    output=probe.wasm
    runner=(node "$here/wasi.mjs" probe.wasm)
fi
"${cmaker[@]}" -S math/minuit2 -B build -DBUILD_TESTING=OFF -DCMAKE_BUILD_TYPE=Release >&2
compile() {
    "${CXX:-c++}" -std=c++17 -O3 -DNDEBUG -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
        -Imath/minuit2/inc -Imath/mathcore/inc -Icore/foundation/inc \
        "$1" build/lib/libMinuit2{,Math}.a -o "$output"
}
run() {
    cmake --build build --parallel "${JOBS:-4}" --target Minuit2 >&2
    compile "$here/native.cpp"
    "${runner[@]}" > "$out/$1.txt"
    echo "$1"
    grep -E '^(result |bits )' "$out/$1.txt"
    if [[ ${BANDS:-0} == 1 ]]; then measure_band "$1"; fi
}
rounds() {
    run "$1-native"
    sed 's/long double/double/g' orig.h > "$header"
    cp "$file" orig.cxx
    sed 's/long double/double/g' orig.cxx > "$file"
    run "$1-double"
    cp orig.h "$header"
    cp orig.cxx "$file"
}
rounds base
patch -p1 < pr.diff >&2
rounds draft
cp "$file" draft.cxx
cp base.cxx "$file"
patch -p1 < narrow.diff >&2
rounds narrow
if [[ ${BANDS:-0} == 1 ]]; then
    cp draft.cxx "$file"
    git apply --whitespace=error-all "$study/percent.patch"
    rounds percent
    report_bands
fi
