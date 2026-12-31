#!/usr/bin/env bash
set -eo pipefail

if [[ $# != 3 ]]; then
    echo "Usage: bash verify.sh ROOT_CHECKOUT_OR_ARCHIVE GOOGLETEST_SOURCE {legacy|idle|count|modern|hybrid|serial}" >&2
    exit 2
fi

input=$1
gtest=$(cd "$2" && pwd)
stage=$3
here=$(cd "$(dirname "$0")" && pwd)
revision=${REVISION:-5a24534344ecfc010308504c07caa97495aa58d6}
scratch=${MINUIT_CHECKS_MPI_DATA:-$HOME/data/minuit-checks/tasks/mpi-audit}
build_type=${BUILD_TYPE:-Release}
jobs=${JOBS:-2}

use_mpi=ON
patches=()
case "$stage" in
    legacy) ;;
    idle) patches=(allow-idle-ranks.patch) ;;
    count) patches=(allow-idle-ranks.patch global-call-counts.patch) ;;
    modern|hybrid|serial) patches=(allow-idle-ranks.patch global-call-counts.patch modern-mpi.patch) ;;
    *) echo "Invalid stage $stage" >&2; exit 2 ;;
esac
if [[ $stage == serial ]]; then
    use_mpi=OFF
fi

mpi_config=()
if [[ $use_mpi == ON ]]; then
    launcher=$(command -v "${MPIEXEC:-mpiexec}")
    wrapper=$(command -v "${MPICXX:-mpicxx}")
    mpi_config=(-DMPIEXEC_EXECUTABLE="$launcher" -DMPI_CXX_COMPILER="$wrapper")
fi

mkdir -p "$scratch"
out=$(mktemp -d "$scratch/$stage-XXXXXX")
echo "Output directory $out"
mkdir "$out/source"
if [[ -f $input ]]; then
    tar -xf "$input" -C "$out/source"
else
    git -C "$input" archive "$revision" math/minuit2 math/mathcore/inc math/mathcore/src core/foundation/inc LICENSE LGPL2_1.txt |
        tar -xf - -C "$out/source"
fi
for patch_name in "${patches[@]}"; do
    (cd "$out/source" && git apply --whitespace=error -) < "$here/$patch_name"
done
if [[ $stage == hybrid ]]; then
    # The two patches add adjacent tests. Match the two lines common to both.
    (cd "$out/source" && git apply -C2 --whitespace=error -) <"$here/../openmp-call-count.patch"
    export OMP_NUM_THREADS=${OMP_NUM_THREADS:-2}
    mpi_config+=(-Dminuit2_omp=ON)
    if [[ $(uname) == Darwin ]]; then
        prefix=${LIBOMP_PREFIX:-$(brew --prefix libomp)}
        export CMAKE_PREFIX_PATH="$prefix${CMAKE_PREFIX_PATH:+:$CMAKE_PREFIX_PATH}"
        export LIBRARY_PATH="$prefix/lib${LIBRARY_PATH:+:$LIBRARY_PATH}"
        export CPLUS_INCLUDE_PATH="$prefix/include${CPLUS_INCLUDE_PATH:+:$CPLUS_INCLUDE_PATH}"
        mpi_config+=("-DOpenMP_CXX_FLAGS=-Xpreprocessor -fopenmp -I$prefix/include"
                    -DOpenMP_CXX_LIB_NAMES=omp "-DOpenMP_omp_LIBRARY=$prefix/lib/libomp.dylib")
    fi
fi
source_dir="$out/source/math/minuit2"

if [[ ${SANITIZE:-} == address ]]; then
    export CXXFLAGS="${CXXFLAGS:-} -fsanitize=address -fno-omit-frame-pointer"
    export ASAN_OPTIONS=${ASAN_OPTIONS:-detect_leaks=0}
fi

cmake -S "$source_dir" -B "$out/build" -DCMAKE_BUILD_TYPE="$build_type" -Dminuit2_mpi="$use_mpi" "${mpi_config[@]}"
cmake --build "$out/build" --parallel "$jobs"
ctest_status=0
ctest --test-dir "$out/build" --timeout 20 --output-on-failure > "$out/ctest.log" 2>&1 || ctest_status=$?
tail -15 "$out/ctest.log"

cmake --install "$out/build" --prefix "$out/install"
cmake -S "$here" -B "$out/check" -DCMAKE_BUILD_TYPE="$build_type" -DCMAKE_PREFIX_PATH="$out/install" \
    -DGTEST_SOURCE="$gtest" -DMINUIT2_SOURCE="$source_dir" \
    -DTEST_SOURCE="${TEST_SOURCE:-$source_dir/test/testMinuit2.cxx}" "${mpi_config[@]}"
cmake --build "$out/check" --parallel "$jobs"

timeout_bin=$(command -v timeout || command -v gtimeout)
test_args=(--gtest_brief=1)
if [[ -n ${GTEST_FILTER:-} ]]; then
    test_args+=("--gtest_filter=$GTEST_FILTER")
fi
status=$ctest_status
if [[ $use_mpi == OFF ]]; then
    "$timeout_bin" -k 3s 30s "$out/check/unit" "${test_args[@]}" \
        > "$out/unit-1.log" 2>&1 || status=$?
else
    read -r -a rank_list <<< "${RANKS:-1 2 4}"
    for ranks in "${rank_list[@]}"; do
        args=("$launcher" -n "$ranks")
        "$timeout_bin" -k 3s 30s "${args[@]}" "$out/check/unit" "${test_args[@]}" \
            > "$out/unit-$ranks.log" 2>&1 || status=$?
        if [[ $stage == count || $stage == modern || $stage == hybrid ]]; then
            "$timeout_bin" -k 3s 60s "${args[@]}" "$out/check/mpi-partitions" > "$out/partitions-$ranks.log" 2>&1 || status=$?
            for grid in grid budget-grid; do
                "$timeout_bin" -k 3s 60s "${args[@]}" "$out/check/mpi-fit" "$grid" \
                    > "$out/$grid-$ranks.csv" 2> "$out/$grid-$ranks.stderr" || status=$?
            done
        fi
    done
fi
echo "Output directory $out"
exit "$status"
