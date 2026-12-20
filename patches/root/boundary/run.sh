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
git init -q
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
variants=(original counted inward combined)
seeds=(24709 24710)
if [[ ${PROBES:-0} == 1 ]]; then
    if [[ ${WASM:-0} == 1 ]]; then echo "Use a native build for probes" >&2; exit 2; fi
    variants=(original all)
    seeds=(24717 24718 24719 24720 24721 24722)
elif [[ ${RECOVERY:-0} == 1 ]]; then
    variants=(before retry fallback wider)
    seeds+=(24711 24712 24713 24714)
    git apply --whitespace=error-all "$here/calls.patch" "$here/inward.patch" "$here/../edm/seed.patch"
fi
for v in "${variants[@]}"; do
    case "$v" in
        all) git apply --whitespace=error-all "$here/calls.patch" "$here/inward.patch" "$here/../edm/seed.patch" "$here/../edm/retry.patch" ;;
        counted) git apply --whitespace=error-all "$here/calls.patch" ;;
        inward) git apply --whitespace=error-all "$here/inward.patch" ;;
        combined) git apply --whitespace=error-all "$here/../edm/seed.patch" "$here/../edm/retry.patch" ;;
        retry) git apply --whitespace=error-all "$here/../edm/retry.patch" ;;
        fallback|wider) git apply --whitespace=error-all "$here/$v.diff" ;;
    esac
    cmake --build build --parallel "${JOBS:-5}" --target Minuit2 >&2
    if [[ ${PROBES:-0} == 1 ]]; then
        compile "$here/sweep.cpp" sweep
        for shape in verify curved; do
            for seed in "${seeds[@]}"; do ./sweep "$seed" "--$shape" > "$v-$shape-$seed.txt"; done
            echo "$v $shape method valid misses tested calls caught false_alarms"
            awk '
                NF != 7 || $1 != (FNR-1) { exit 2 }
                { for (i=2; i<=7; ++i) total[$1,i] += $i }
                END {
                    if (NR != 18) exit 2
                    for (m=0; m<3; ++m)
                        print m, total[m,2], total[m,3], total[m,4], total[m,5], total[m,6], total[m,7]
                }
            ' "$v-$shape"-*.txt
        done
        continue
    fi
    compile "$top/checks/maps/native.cpp" "$exe"
    "${runner[@]}" > "$v-fits.txt"
    echo "$v"
    grep '^result' "$v-fits.txt"
    if [[ ${WASM:-0} == 1 ]]; then continue; fi
    compile "$here/../edm/gaussian.cpp" gaussian
    ./gaussian < inputs.txt > "$v.txt"
    compile "$here/sweep.cpp" sweep
    for seed in "${seeds[@]}"; do ./sweep "$seed" > "$v-$seed.txt"; done
done
if [[ ${WASM:-0} != 1 && ${PROBES:-0} != 1 ]]; then
    python3 "$here/../edm/grid.py" "${variants[@]/%/.txt}"
    echo "file pass gained lost false_ok infeasible count_mismatches calls"
    for seed in "${seeds[@]}"; do
        awk -f "$here/score.awk" "${variants[@]/%/-$seed.txt}"
    done
fi
if [[ -n $out ]]; then cp ./*.txt "$out/"; fi
