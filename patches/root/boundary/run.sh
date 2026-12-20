#!/usr/bin/env bash
# Run the actual ROOT draft, with the proposals applied one at a time.
set -euo pipefail
repo=${1:?Usage: run.sh /path/to/root [output-directory]}
out=${2:-}
here=$(cd "$(dirname "$0")" && pwd)
top=$(cd "$here/../../.." && pwd)
tasks="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks"
mkdir -p "$tasks"
work=$(mktemp -d "$tasks/boundary.XXXXXXXX")
trap 'rm -r "$work"' EXIT
if [[ -n $out ]]; then
    mkdir -p "$out"
    out=$(cd "$out" && pwd)
fi
if [[ $repo == - ]]; then
    tar -xf - -C "$work"
else
    git -C "$repo" archive 69784e8243adead44187addc5d2a9c233203d022 math/minuit2 math/mathcore/{inc,src} \
        core/foundation/inc LICENSE LGPL2_1.txt | tar -xf - -C "$work"
fi
cd "$work"
cmaker=(cmake)
runner=(./native)
exe=native
if [[ ${WASM:-0} == 1 ]]; then
    cmaker=(emcmake cmake)
    CXX=em++
    exe=native.wasm
    runner=(node "$top/checks/maps/wasi.mjs" native.wasm)
fi
"${cmaker[@]}" -S math/minuit2 -B build -DBUILD_TESTING=OFF -DCMAKE_BUILD_TYPE=Release >&2
compile() {
    "${CXX:-c++}" -std=c++17 -O3 -DNDEBUG -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
        -Imath/minuit2/inc -Imath/mathcore/inc -Icore/foundation/inc "$1" build/lib/libMinuit2{,Math}.a -o "$2"
}
python3 "$here/../edm/grid.py" > inputs.txt
for v in original counted inward combined; do
    case "$v" in
        counted) git apply --whitespace=error-all "$here/calls.patch" ;;
        inward) git apply --whitespace=error-all "$here/inward.patch" ;;
        combined) git apply --whitespace=error-all "$here/../edm/seed.patch" "$here/../edm/retry.patch" ;;
    esac
    cmake --build build --parallel "${JOBS:-5}" --target Minuit2 >&2
    compile "$top/checks/maps/native.cpp" "$exe"
    "${runner[@]}" > "$v-fits.txt"
    echo "$v"
    grep '^result' "$v-fits.txt"
    if [[ ${WASM:-0} == 1 ]]; then continue; fi
    compile "$here/../edm/gaussian.cpp" gaussian
    ./gaussian < inputs.txt > "$v.txt"
    compile "$here/sweep.cpp" sweep
    for seed in 24709 24710; do ./sweep "$seed" > "$v-$seed.txt"; done
done
if [[ ${WASM:-0} != 1 ]]; then
    python3 "$here/../edm/grid.py" {original,counted,inward,combined}.txt
    echo "file pass gained lost false_ok infeasible count_mismatches calls"
    for seed in 24709 24710; do
        awk -f "$here/score.awk" {original,counted,inward,combined}-$seed.txt
    done
fi
if [[ -n $out ]]; then cp ./*.txt "$out/"; fi
