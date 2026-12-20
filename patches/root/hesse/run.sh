#!/usr/bin/env bash
# Compare the published PR and a candidate patch without touching any checkout.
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
work=$(mktemp -d "$tasks/hesse.XXXXXXXX")
trap 'rm -r "$work"' EXIT
base=69784e8243adead44187addc5d2a9c233203d022
if [[ $root == - ]]; then
    tar -xf - -C "$work"
else
    git -C "$root" archive "$base" math/minuit2 math/mathcore/{inc,src} core/foundation/inc LICENSE LGPL2_1.txt |
        tar -xf - -C "$work"
fi
cd "$work"
git apply --check --whitespace=error-all "$here/spacing.patch"
cmake -S math/minuit2 -B build -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF >&2
run_build() {
    cmake --build build --parallel "${JOBS:-4}" --target Minuit2 >&2
    for app in curvature fitgrid; do
        "${CXX:-c++}" -std=c++17 -O3 -DNDEBUG -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
            -Imath/minuit2/inc -Imath/mathcore/inc -Icore/foundation/inc \
            "$here/$app.cpp" build/lib/libMinuit2{,Math}.a -o "$app"
        "./$app" > "$1.$app"
    done
}
run_build pr
git apply --whitespace=error-all "$here/resolution.patch"
run_build diagnostic
echo "suite n downgraded wrong_before wrong_after accurate_kept accurate_lost"
for suite in curvature fitgrid; do
    awk -v suite="$suite" -f "$here/resolution.awk" "pr.$suite" "diagnostic.$suite"
done
git apply -R "$here/resolution.patch"
git apply "$here/spacing.patch"
run_build candidate
for suite in curvature fitgrid; do
    echo "$suite   total pass gained lost flagged_good_but_missed calls"
    for variant in pr candidate; do
        awk -v name="$variant" -v suite="$suite" '
        FNR == 1 { next }
        {
            row = ""
            for (i = 1; i <= (suite == "curvature" ? 6 : 7); i++) row = row " " $i
            if (suite == "curvature") {
                valid = $9 == 3
                good = valid && $7 >= 0.99 && $7 <= 1.01
            } else {
                valid = $10 == 1
                good = valid && $9 >= -1e-8 && $9 <= 0.01
            }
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
        }' "pr.$suite" "$variant.$suite"
    done
done
if [[ -n $out ]]; then cp ./*.curvature ./*.fitgrid "$out/"; fi
