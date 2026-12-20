#!/usr/bin/env bash
# Compare the published PR and alternative coordinates without touching any checkout.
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
work=$(mktemp -d "$tasks/coordinates.XXXXXXXX")
trap 'rm -r "$work"' EXIT
base=69784e8243adead44187addc5d2a9c233203d022
if [[ $root == - ]]; then
    tar -xf - -C "$work"
else
    git -C "$root" archive "$base" math/minuit2 math/mathcore/{inc,src} core/foundation/inc LICENSE LGPL2_1.txt |
        tar -xf - -C "$work"
fi
cd "$work"
cmake -S math/minuit2 -B build -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF >&2
cmake --build build --parallel "${JOBS:-4}" --target Minuit2 >&2
"${CXX:-c++}" -std=c++17 -O3 -Wall -Wextra "$here/test.cpp" -o test
./test
for app in coordinates probes; do
    "${CXX:-c++}" -std=c++17 -O3 -DNDEBUG -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
        -Imath/minuit2/inc -Imath/mathcore/inc -Icore/foundation/inc \
        "$here/$app.cpp" build/lib/libMinuit2{,Math}.a -o "$app"
done
./probes > probes.txt
cat probes.txt
for method in root angle scaled cubic; do
    for checks in none all; do
        ./coordinates "$method" "$checks" > "$method-$checks.txt"
    done
done
for checks in restart inward; do
    ./coordinates scaled "$checks" > "scaled-$checks.txt"
done
awk -f "$here/score.awk" root-none.txt root-all.txt angle-none.txt angle-all.txt \
   cubic-none.txt cubic-all.txt scaled-{none,restart,inward,all}.txt
if [[ -n $out ]]; then cp ./*-*.txt probes.txt "$out/"; fi
