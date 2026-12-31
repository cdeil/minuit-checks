#!/usr/bin/env bash
# Run from a standalone validation scratch directory.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
validation="$here/../../root/validation-1231"
out=${1:-derivative-audit}
mkdir -p "$out"
out=$(cd "$out" && pwd)
test -d base/math/minuit2
base_derivator="$out/NumericalDerivator.cxx"
# NumericalDerivator is omitted by the standalone CMake target. Its unused
# TMath include pulls in ROOT headers that are not in the standalone archive.
sed '/#include <TMath.h>/d' base/math/minuit2/src/NumericalDerivator.cxx > "$base_derivator"
parameter_settings=base/math/mathcore/src/ParameterSettings.cxx

for variant in base g2-limit-product unavailable-seed-hessian; do
    bash "$validation/probe.sh" "$variant" "$here/seed-examples.cxx" "$out/seed-$variant"
    "$out/seed-$variant"
    bash "$validation/probe.sh" "$variant" "$here/derivative-grid.cxx" "$out/grid-$variant"
    "$out/grid-$variant" > "$out/$variant.csv"
    bash "$validation/probe.sh" "$variant" "$here/two-well.cxx" "$out/wells-$variant"
    "$out/wells-$variant" > "$out/wells-$variant.csv"
done
"$out/grid-base" --derivatives > "$out/derivatives.csv"

for variant in base fixed-gradient-limit; do
    bash "$validation/probe.sh" "$variant" "$here/fixed-worker.cxx" "$out/worker-$variant" \
        "$base_derivator" "$parameter_settings"
    "$out/worker-$variant" > "$out/worker-$variant.csv"
done

bash "$validation/probe.sh" base "$here/cache-recheck.cxx" "$out/cache-base" \
    "$base_derivator" "$parameter_settings"
"$out/cache-base"
cache_work="$out/cache-patch"
header=math/minuit2/inc/Minuit2/NumericalDerivator.h
source=math/minuit2/src/NumericalDerivator.cxx
mkdir -p "$cache_work/$(dirname "$header")" "$cache_work/$(dirname "$source")"
cp "base/$header" "$cache_work/$header"
cp "base/$source" "$cache_work/$source"
sed '/^diff --git a\/math\/minuit2\/test\/testMinuit2.cxx/,$d' "$here/../numerical-derivative-cache.patch" |
    patch -s -p1 -d "$cache_work"
sed '/#include <TMath.h>/d' "$cache_work/$source" > "$cache_work/NumericalDerivator.cxx"
# Put the patched header ahead of the baseline include tree.
c++ -std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes -DHAS_CLEAR_VALUE_CACHE \
    -I"$cache_work/math/minuit2/inc" -Ibin/base/inc -Ibase/math/mathcore/inc -Ibase/core/foundation/inc \
    "$here/cache-recheck.cxx" "$cache_work/NumericalDerivator.cxx" "$parameter_settings" \
    bin/base/lib/libMinuit2.a bin/base/lib/libMinuit2Math.a -o "$out/cache-patched"
"$out/cache-patched"

python3 "$here/score.py" --derivatives "$out/derivatives.csv" "$out/base.csv" "$out/g2-limit-product.csv" > "$out/g2.txt"
python3 "$here/score.py" "$out/base.csv" "$out/unavailable-seed-hessian.csv" > "$out/seed.txt"
python3 "$here/score.py" --workers "$out/worker-base.csv" "$out/worker-fixed-gradient-limit.csv" > "$out/workers.txt"

python3 "$here/score.py" --two-wells "$out/wells-base.csv" "$out/wells-g2-limit-product.csv" > "$out/wells-g2.txt"
python3 "$here/score.py" --two-wells "$out/wells-base.csv" "$out/wells-unavailable-seed-hessian.csv" > "$out/wells-seed.txt"
