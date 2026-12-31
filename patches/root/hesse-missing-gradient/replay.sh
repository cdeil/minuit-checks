#!/usr/bin/env bash
# Run in the standalone validation scratch directory with a baseline compilation.
set -euo pipefail
p=$(cd "$(dirname "$0")" && pwd)
[[ -f .minuit2-validation && -d bin/base/lib ]] || exit 2
out=$PWD/missing-gradient
mkdir -p "$out"
flags=(-std=c++17 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes -DNDEBUG -Ibin/base/inc
       -Ibase/math/mathcore/inc -Ibase/core/foundation/inc -Ibase/math/minuit2/src)
names=(base hesse-gradient hesse-estimate hesse-missing hesse-scale)
for name in "${names[@]}"; do
    echo "$name"
    objects=()
    if [[ $name != base ]]; then
        mkdir -p "$out/$name/math/minuit2/src"
        cp base/math/minuit2/src/MnHesse.cxx "$out/$name/math/minuit2/src/"
        (cd "$out/$name" && git apply --whitespace=error -) <"$p/$name.patch"
        "${CXX:-c++}" -O3 "${flags[@]}" -c "$out/$name/math/minuit2/src/MnHesse.cxx" -o "$out/$name.o"
        objects=("$out/$name.o")
    fi
    for case in offset simplex narrow; do
        exe=$out/$name-$case
        "${CXX:-c++}" -O2 "${flags[@]}" "$p/$case.cxx" ${objects[@]+"${objects[@]}"} \
            bin/base/lib/libMinuit2{,Math}.a -pthread -o "$exe"
        "$exe" >"$exe.txt"
    done
    cat "$out/$name-offset.txt"
done
for case in simplex narrow; do
    files=()
    for name in "${names[@]}"; do files+=("$out/$name-$case.txt"); done
    python3 "$p/score.py" "${files[@]}"
done
