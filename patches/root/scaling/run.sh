#!/usr/bin/env bash
# Four independent builds in a temporary archive, with the same compiler and flags.
set -euo pipefail
root=${1:?Usage: run.sh /path/to/root [output-directory]}
out=${2:-}
if [[ -n $out ]]; then
    mkdir -p "$out"
    out=$(cd "$out" && pwd)
fi
here=$(cd "$(dirname "$0")" && pwd)
tasks="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks"
mkdir -p "$tasks"
work=$(mktemp -d "$tasks/root-scale.XXXXXXXX")
trap 'rm -r "$work"' EXIT
base=13fa4754e611b6dafe036acd253b5e841ea5b4d2
if [[ $root == - ]]; then
    tar -xf - -C "$work"
else
    git -C "$root" archive "$base" math/minuit2 math/mathcore/{inc,src} core/foundation/inc LICENSE LGPL2_1.txt |
        tar -xf - -C "$work"
fi
cd "$work"
cmake -S math/minuit2 -B build -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF >&2
run_build() {
    cmake --build build --parallel "${JOBS:-4}" --target Minuit2 >&2
    for app in models strategy; do
        "${CXX:-c++}" -std=c++17 -O3 -DNDEBUG -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
            -Imath/minuit2/inc -Imath/mathcore/inc -Icore/foundation/inc \
            "$here/$app.cpp" build/lib/libMinuit2{,Math}.a -o "$app"
        "./$app" > "$1.$app"
    done
    if [[ $1 == base ]]; then
        ./models scale10 > scale10.models
        ./models step > step.models
    fi
}
run_build base
git apply "$here/scalar.patch"
run_build scalar
git apply -R "$here/scalar.patch"
git apply "$here/seed.patch"
run_build seed
git apply "$here/scalar.patch"
run_build both

# Compare the same physical problem row by row. Count an invalid result as a miss.
for suite in strategy models; do
    echo "$suite   total pass gained lost valid_misses calls"
    runs=(base scalar seed both)
    if [[ $suite == models ]]; then runs+=(scale10 step); fi
    for variant in "${runs[@]}"; do
        awk -v name="$variant" -v suite="$suite" '
        FNR == 1 { next }
        {
            row = ""
            for (i = 1; i <= (suite == "strategy" ? 4 : 7); i++) row = row " " $i
            excess = $(NF-3)
            valid = $(NF-2)
            good = valid == 1 && excess >= -1e-8 && excess < 0.01
        }
        NR == FNR { ref[FNR] = good; keys[FNR] = row; count++; next }
        {
            if (keys[FNR] != row) exit 2
            total++
            pass += good
            gained += good && !ref[FNR]
            lost += !good && ref[FNR]
            bad += valid && !good
            calls += $NF
        }
        END {
            if (total != count || total == 0) exit 2
            printf "%-10s %d %d %d %d %d %d\n", name, total, pass, gained, lost, bad, calls
        }' "base.$suite" "$variant.$suite"
    done
done
if [[ -n $out ]]; then cp ./*.strategy ./*.models "$out/"; fi
