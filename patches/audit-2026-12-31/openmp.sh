#!/usr/bin/env bash
# Run in the standalone validation scratch directory, after check.sh base.
set -euo pipefail
p=$(cd "$(dirname "$0")" && pwd)
[[ -f .minuit2-validation && -d base/math/minuit2 && -f gt/lib/libgtest.a ]] || exit 2
out=$PWD/parallel
mkdir -p "$out"
cxx=${CXX:-c++}
compile=(-std=c++17 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes -pthread)
link=(-fopenmp)
setup=()
if [[ $(uname) == Darwin ]]; then
    prefix=${LIBOMP_PREFIX:-$(brew --prefix libomp)}
    # ExampleCMakeBuild configures an independent consumer.
    export CMAKE_PREFIX_PATH="$prefix${CMAKE_PREFIX_PATH:+:$CMAKE_PREFIX_PATH}"
    export LIBRARY_PATH="$prefix/lib${LIBRARY_PATH:+:$LIBRARY_PATH}"
    export CPLUS_INCLUDE_PATH="$prefix/include${CPLUS_INCLUDE_PATH:+:$CPLUS_INCLUDE_PATH}"
    compile+=(-Xpreprocessor -fopenmp -I"$prefix/include")
    link=(-L"$prefix/lib" "-Wl,-rpath,$prefix/lib" -lomp)
    setup+=("-DOpenMP_CXX_FLAGS=-Xpreprocessor -fopenmp -I$prefix/include"
            -DOpenMP_CXX_LIB_NAMES=omp "-DOpenMP_omp_LIBRARY=$prefix/lib/libomp.dylib")
else
    compile+=(-fopenmp)
fi
for name in original corrected; do
    src=$out/$name-src
    mkdir -p "$src"
    for path in math/minuit2 math/mathcore/inc math/mathcore/src core/foundation/inc LICENSE LGPL2_1.txt; do
        mkdir -p "$src/$(dirname "$path")"
        rsync -rc "base/$path" "$src/$(dirname "$path")/"
    done
    if [[ $name == corrected ]]; then
        (cd "$src" && git apply --whitespace=error -) <"$p/openmp-call-count.patch"
    fi
    flags=(-I"$src/math/minuit2/inc" -I"$src/math/mathcore/inc" -I"$src/core/foundation/inc")
    for mode in Release Debug; do
        build=$out/$name-$mode
        tests=gt
        opts=(-O2 -DNDEBUG)
        if [[ $mode == Debug ]]; then
            tests=gt-asan
            opts=(-O0 -g -fsanitize=address -fno-omit-frame-pointer)
        fi
        log=$build.log
        cmake -G Ninja -S "$src/math/minuit2" -B "$build" -DCMAKE_BUILD_TYPE="$mode" \
              -Dminuit2_omp=ON -DBUILD_TESTING=ON "-DCMAKE_CXX_FLAGS=${opts[*]}" "${setup[@]}" >"$log" 2>&1
        cmake --build "$build" --parallel "${JOBS:-3}" >>"$log" 2>&1
        libs=("$build"/lib/libMinuit2{,Math}.a)
        if [[ $mode == Release ]]; then
            ctest --test-dir "$build" --output-on-failure -j 2 >"$build.ctest" 2>&1
            grep 'tests passed' "$build.ctest"
        fi
        if [[ $name == original ]]; then
            # The standalone source list omits the switch used to enable gradients.
            # Compile the unchanged source explicitly so we can exercise the old implementation.
            if "$cxx" "${compile[@]}" "${opts[@]}" "${flags[@]}" "$p/openmp-calls.cxx" \
                "${libs[@]}" "${link[@]}" -o "$build/unmodified" >"$build.link" 2>&1; then
                echo "Unexpectedly linked original build" >&2
                exit 1
            fi
            grep -q SetParallelOMP "$build.link"
            libs+=("$src/math/minuit2/src/GradientCalculator.cxx")
            testfile=$out/new-test.cxx
            (cd "$src" && git apply --include=math/minuit2/test/testMinuit2.cxx -) <"$p/openmp-call-count.patch"
            cp "$src/math/minuit2/test/testMinuit2.cxx" "$testfile"
            cp base/math/minuit2/test/testMinuit2.cxx "$src/math/minuit2/test/testMinuit2.cxx"
        else
            testfile=$src/math/minuit2/test/testMinuit2.cxx
        fi
        "$cxx" "${compile[@]}" "${opts[@]}" "${flags[@]}" -Igtest/googletest/include "$testfile" \
            "${libs[@]}" "$tests"/lib/libgtest{_main,}.a "${link[@]}" -o "$build/check"
        if ASAN_OPTIONS=detect_leaks=0 "$build/check" --gtest_brief=1 >"$build.test" 2>&1; then
            if [[ $name == original ]]; then echo "No race observed in gtest" >&2; fi
        else
            [[ $name == original ]] && grep -q 'FAILED.*OpenMPGradient' "$build.test" || exit 1
        fi
        echo "$name $mode"
        grep -E 'PASSED|FAILED' "$build.test"
        if [[ $mode == Release ]]; then
            "$cxx" "${compile[@]}" "${opts[@]}" "${flags[@]}" "$p/openmp-calls.cxx" \
                "${libs[@]}" "${link[@]}" -o "$build/probe"
            for run in 1 2 3; do
                "$build/probe" >"$build-$run.csv"
            done
        fi
    done
done
python3 "$p/openmp.py" "$out"
