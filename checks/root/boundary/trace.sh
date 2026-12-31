#!/usr/bin/env bash
# Record the published draft and the same build with only the inward check.
set -euo pipefail
repo=${1:?Usage: trace.sh /path/to/root}
here=$(cd "$(dirname "$0")" && pwd)
tasks="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks"
mkdir -p "$tasks"
work=$(mktemp -d "$tasks/turning.XXXXXXXX")
trap 'rm -r "$work"' EXIT
git -C "$repo" archive 69784e8243adead44187addc5d2a9c233203d022 math/minuit2 math/mathcore/{inc,src} \
    core/foundation/inc LICENSE LGPL2_1.txt | tar -xf - -C "$work"
cd "$work"
cmake -S math/minuit2 -B build -DBUILD_TESTING=OFF -DCMAKE_BUILD_TYPE=Release >&2
# The model sees only x. Log u at the entry to the existing transformation.
awk '/^double MnFcnCaller::operator\(\)/ { capture=1 }
     {print}
     capture && /^\{/ { print "   extern void RecordAngle(double); RecordAngle(v(0));"; capture=0 }' \
    math/minuit2/src/MnFcn.cxx > observer.cpp
for v in original inward; do
    if [[ $v == inward ]]; then git apply --whitespace=error-all "$here/inward.patch"; fi
    cmake --build build --parallel "${JOBS:-5}" --target Minuit2 >&2
    "${CXX:-c++}" -std=c++17 -O3 -DNDEBUG -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
        -Imath/minuit2/inc -Imath/mathcore/inc -Icore/foundation/inc "$here/trace.cpp" observer.cpp \
        build/lib/libMinuit2{,Math}.a -o fit
    ./fit > "$v.json"
done
printf '[%s,%s]\n' "$(cat original.json)" "$(cat inward.json)"
