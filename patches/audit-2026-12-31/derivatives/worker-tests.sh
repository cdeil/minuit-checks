#!/usr/bin/env bash
# Add the two missing compilation units to a standalone build. The integrated
# ROOT build provides them automatically. Run after check.sh in validation-1231.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
name=${1:-worker-fixed-values}
[[ "$name" == worker-fixed-values || "$name" == numerical-derivative-cache ]] || exit 2
out=$(mktemp -d "$PWD/worker-tests-XXXXXXXX")
echo "$out"
mkdir -p "$out"/math/minuit2/{inc/Minuit2,src,test}
for file in inc/Minuit2/NumericalDerivator.h src/NumericalDerivator.cxx test/testMinuit2.cxx; do
    cp "base/math/minuit2/$file" "$out/math/minuit2/$file"
done
if [[ $name == worker-fixed-values ]]; then
    patch="$here/worker-fixed-values.patch"
else
    patch="$here/../numerical-derivative-cache.patch"
fi
(cd "$out" && git apply --include='math/minuit2/*' --whitespace=error -) < "$patch"
sed 's/^#ifndef MATHCORE_STANDALONE$/#if 1/' "$out/math/minuit2/test/testMinuit2.cxx" > "$out/test.cxx"
for label in before release debug; do
    src=$out
    tests=gt
    lib=bin/base
    flags=(-O2 -DNDEBUG)
    if [[ $label == before ]]; then
        src=base
    elif [[ $label == debug ]]; then
        tests=gt-asan
        lib=Debug
        flags=(-g -fsanitize=address -fno-omit-frame-pointer)
    fi
    sed '/#include <TMath.h>/d' "$src/math/minuit2/src/NumericalDerivator.cxx" > "$out/derivator.cxx"
    c++ -std=c++17 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes "${flags[@]}" \
        -I"$src/math/minuit2/inc" -Ibase/math/minuit2/inc -Ibase/math/mathcore/inc \
        -Ibase/core/foundation/inc -Igtest/googletest/include "$out/test.cxx" \
        "$out/derivator.cxx" base/math/mathcore/src/ParameterSettings.cxx \
        "$lib"/lib/libMinuit2{,Math}.a "$tests"/lib/libgtest{_main,}.a -pthread -o "$out/$label"
    if [[ $label == before ]]; then
        if "$out/$label" --gtest_brief=1 > "$out/$label.log" 2>&1; then
            echo 'Regression failed to distinguish builds' >&2
            exit 1
        fi
        grep 'FAILED.*Minuit2.NumericalDerivator' "$out/$label.log" | head -1
    else
        "$out/$label" --gtest_brief=1 > "$out/$label.log" 2>&1
        tail -2 "$out/$label.log"
    fi
done
