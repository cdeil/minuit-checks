#!/usr/bin/env bash
# Link the trial's two translation units with the baseline standalone archive.
set -euo pipefail

src=$(cd "${1:?Usage: probes.sh BASELINE_SOURCE BASELINE_BUILD OUTPUT}" && pwd)
build=$(cd "${2:?Baseline standalone build}" && pwd)
out=${3:?New scratch directory}
here=$(cd "$(dirname "$0")" && pwd)
probes=$here/..
compiler=${CXX:-c++}

mkdir "$out"
out=$(cd "$out" && pwd)
trial=$out/stencil-src
mkdir -p "$trial/math/minuit2/src" "$out/base" "$out/stencil" "$out/wells"
cp "$src/math/minuit2/src/"{MnFunctionCross,MnContours}.cxx "$trial/math/minuit2/src/"
patch -s -d "$trial" -p1 < "$here/stencil.patch"
flags=(-std=c++17 -O3 -DNDEBUG -DMATHCORE_STANDALONE -DROOT_Math_VecTypes)
incs=(-I"$src/math/minuit2/inc" -I"$src/math/mathcore/inc" -I"$src/core/foundation/inc")
libs=("$build/lib/libMinuit2.a" "$build/lib/libMinuit2Math.a")
objects=()
for name in MnFunctionCross MnContours; do
    obj="$out/$name.o"
    "$compiler" "${flags[@]}" "${incs[@]}" -c "$trial/math/minuit2/src/$name.cxx" -o "$obj"
    objects+=("$obj")
done

for variant in base stencil; do
    for probe in independent/{counterexamples,correlated-grid,shoulder-grid,wells-grid} alternative/remote-well oblique-wells call-budget; do
        exe=$out/$variant/${probe##*/}
        if [[ $variant == base ]]; then
            "$compiler" "${flags[@]}" "${incs[@]}" "$probes/$probe.cxx" "${libs[@]}" -o "$exe"
        else
            "$compiler" "${flags[@]}" "${incs[@]}" "$probes/$probe.cxx" "${objects[@]}" "${libs[@]}" -o "$exe"
        fi
    done

    dir=$out/$variant
    for probe in correlated-grid shoulder-grid wells-grid; do
        for single in 0 1; do
            "$dir/$probe" "$single" > "$dir/$probe-$single.txt"
        done
    done
    "$dir/call-budget" > "$dir/budget.txt"
    "$dir/oblique-wells" 1 30000 949 > "$out/wells/$variant-949.txt"
    "$dir/oblique-wells" 0 30000 949 > "$dir/oblique-wells-0.txt"

    for single in 0 1; do
        for target in budget shoulder wells; do
            "$dir/counterexamples" "$target" "$single"
        done
    done
    for precision in float double; do
        "$dir/remote-well" "$precision"
        "$dir/remote-well" "$precision" stiff
    done
done
cp "$out/base/oblique-wells-0.txt" "$out/wells/double-949.txt"
for probe in correlated-grid shoulder-grid wells-grid oblique-wells; do
    cmp "$out/base/$probe-0.txt" "$out/stencil/$probe-0.txt"
done

export PYTHONDONTWRITEBYTECODE=1
python3 "$probes/independent/score-grid.py" \
    "$out/base/correlated-grid-1.txt" "$out/stencil/correlated-grid-1.txt" "$out/base/correlated-grid-0.txt"
for probe in shoulder-grid wells-grid; do
    python3 "$probes/independent/score-shoulder.py" \
        "$out/base/$probe-1.txt" "$out/stencil/$probe-1.txt" "$out/base/$probe-0.txt"
done
python3 "$probes/check_wells.py" "$out/wells" stencil --quick
for variant in base stencil; do
    awk 'NR > 1 { valid += $4; mismatch += ($7 != $8); over += ($8 > $2); valid_over += ($4 && $8 > $2) }
         END { print NR - 1, valid, mismatch, over, valid_over }' "$out/$variant/budget.txt"
done
