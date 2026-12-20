#!/usr/bin/env bash
# Feed the published PR's large-angle GoogleTest the x87 sine and cosine.
set -euo pipefail
repo=${1:?Usage: x87.sh /path/to/root}
here=$(cd "$(dirname "$0")" && pwd)
tasks="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks"
mkdir -p "$tasks"
work=$(mktemp -d "$tasks/x87.XXXXXXXX")
trap 'rm -r "$work"' EXIT
base=13fa4754e611b6dafe036acd253b5e841ea5b4d2
pr=69784e8243adead44187addc5d2a9c233203d022
file=math/minuit2/src/MnParameterTransformation.cxx
if [[ $repo == - ]]; then
    tar xf - -C "$work"
else
    git -C "$repo" archive "$pr" math/minuit2 math/mathcore/{inc,src} core/foundation/inc LICENSE LGPL2_1.txt | tar xf - -C "$work"
    git -C "$repo" show "$base:$file" > "$work/parent.cxx"
fi
cd "$work"
test "$(uname -m)" = x86_64
cmake -S math/minuit2 -B build -DCMAKE_BUILD_TYPE=Release > configure.log
cmake --build build --parallel "${JOBS:-4}" --target Minuit2 > build.log
flags=(-std=c++17 -O2 -DNDEBUG -DMATHCORE_STANDALONE -DROOT_Math_VecTypes
    -Imath/minuit2/inc -Imath/mathcore/inc -Icore/foundation/inc
    -fno-builtin-sinl -fno-builtin-cosl)
testfile=math/minuit2/test/testMinuit2.cxx
g++ "${flags[@]}" -c "$testfile" -o mixed.o
git apply "$here/sine-test.patch"
g++ "${flags[@]}" -c "$testfile" -o same.o
cp "$file" draft.cxx
for variant in draft narrow percent; do
    if [[ $variant == narrow ]]; then
        cp parent.cxx "$file"
        git apply "$here/../../../checks/minuit2-limits/narrow.diff"
    elif [[ $variant == percent ]]; then
        cp draft.cxx "$file"
        git apply --whitespace=error-all "$here/percent.patch"
        g++ "${flags[@]}" -c "$testfile" -o same.o
    fi
    # Link this object ahead of the archive to select just this variant.
    g++ "${flags[@]}" -c "$file" -o trafo.o
    libs=(trafo.o build/lib/libMinuit2{,Math}.a -lgtest_main -lgtest -pthread)
    g++ same.o "${libs[@]}" -o native
    ./native > native.log || { tail -30 native.log; exit 1; }
    echo "$variant native"
    grep -F '[  PASSED  ]' native.log
    for test in mixed same; do
        g++ "$test.o" "$here/x87.cpp" "${libs[@]}" -Wl,--wrap=sinl,--wrap=cosl,--wrap=sincosl -o probe
        status=0
        ./probe --gtest_filter=Minuit2.TwoSidedTransformationNearLimit > result || status=$?
        echo "$variant x87 $test exit=$status"
        if [[ $test == mixed ]]; then
            grep 'The difference between' result
            [[ $status == 1 && $(grep -c 'The difference between' result) == 3 ]]
        else
            test "$status" -eq 0
            grep -F '[  PASSED  ] 1 test' result
        fi
    done
done
