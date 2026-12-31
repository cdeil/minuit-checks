#!/usr/bin/env bash
# Build the trace probes against a clean standalone ROOT source and baseline library.
set -euo pipefail

src=$(cd "${1:?Usage: run.sh ROOT_SOURCE BASELINE_BUILD PYTHON NEW_OUTPUT}" && pwd)
base=$(cd "${2:?Baseline standalone build}" && pwd)
py=${3:?Python with pybind11, NumPy and SciPy}
out=${4:?New scratch directory}
here=$(cd "$(dirname "$0")" && pwd)
profile=$(cd "$here/.." && pwd)
compiler=${CXX:-c++}
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1

mkdir "$out"
out=$(cd "$out" && pwd)
working=$out/source
mkdir -p "$working/math" "$working/core"
cp "$src/LICENSE" "$src/LGPL2_1.txt" "$working"
cp -R "$src/math/mathcore" "$src/math/minuit2" "$working/math"
cp -R "$src/core/foundation" "$working/core"
patch -s -d "$working" -p1 < "$profile/experiments/guarded.patch"
cmake -S "$working/math/minuit2" -B "$out/build" -G Ninja -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF -DCMAKE_POSITION_INDEPENDENT_CODE=ON \
    > "$out/build.log" 2>&1
cmake --build "$out/build" --parallel 2 >> "$out/build.log" 2>&1

read -r -a pyincludes <<< "$("$py" -m pybind11 --includes)"
flags=(-std=c++17 -O3 -DNDEBUG -DMATHCORE_STANDALONE -DROOT_Math_VecTypes -fPIC)
if [[ $(uname) == Darwin ]]; then
    linker=(-bundle -undefined dynamic_lookup)
else
    linker=(-shared)
fi
for name in base guarded two-starts; do
    mkdir "$out/$name"
    includes=(-I"$src/math/minuit2/inc" -I"$src/math/mathcore/inc" -I"$src/core/foundation/inc")
    libs=("$base/lib/libMinuit2.a" "$base/lib/libMinuit2Math.a")
    objects=()
    if [[ $name != base ]]; then
        tree=$out/$name/sources
        mkdir -p "$tree/math/minuit2/src"
        original=$tree/math/minuit2/src/MnFunctionCross.cxx
        cp "$working/math/minuit2/src/MnFunctionCross.cxx" "$original"
        if [[ $name == two-starts ]]; then
            patch -s -d "$tree" -p1 < "$profile/experiments/two-starts.patch"
        fi
        cross=$out/$name/MnFunctionCross.cxx
        "$py" -B "$here/instrument.py" "$original" "$cross"
        includes=(-I"$working/math/minuit2/inc" -I"$working/math/mathcore/inc" -I"$working/core/foundation/inc")
        libs=("$out/build/lib/libMinuit2.a" "$out/build/lib/libMinuit2Math.a")
        "$compiler" "${flags[@]}" "${includes[@]}" -c "$cross" -o "$out/$name/cross.o"
        objects=("$out/$name/cross.o")
    fi
    "$compiler" "${flags[@]}" "${includes[@]}" "${pyincludes[@]}" "${linker[@]}" \
        "$here/poisson-bind.cxx" ${objects[@]+"${objects[@]}"} "${libs[@]}" -o "$out/$name/basin.so"
    "$compiler" "${flags[@]}" "${includes[@]}" "$profile/oblique-wells.cxx" \
        ${objects[@]+"${objects[@]}"} "${libs[@]}" -o "$out/$name/oblique"
    PYTHONPATH="$out/$name" "$py" -B "$here/poisson.py" > "$out/$name/run.jsonl" 2> "$out/$name/run.trace"
    for id in 950 3099 4070 20827; do
        "$out/$name/oblique" 1 "$((id + 1))" 949 "$id" > "$out/$name/well-$id-float.txt" 2> "$out/$name/well-$id.trace"
        if [[ $name == base ]]; then
            "$out/$name/oblique" 0 "$((id + 1))" 949 "$id" > "$out/$name/well-$id-double.txt"
        fi
    done
done

for flag in stable gradient; do
    PYTHONPATH="$out/base" "$py" -B "$here/poisson.py" --"$flag" > "$out/base/$flag.jsonl" 2> "$out/base/$flag.trace"
done
PYTHONPATH="$profile" "$py" -B "$here/conditionals.py" "$out"
PYTHONPATH="$profile" "$py" -B "$here/score.py" "$out/base/stable.jsonl" "$out/base/gradient.jsonl"
