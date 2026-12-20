#!/usr/bin/env bash
# Rebuild the Minuit2 libraries. Run unchanged RooFit tests with the same ROOT 6.42.02 host.
set -euo pipefail
repo=${1:?Usage: roofit.sh /path/to/root [--pack] or roofit.sh -}
here=$(cd "$(dirname "$0")" && pwd)
tasks="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks"
mkdir -p "$tasks"
work=$(mktemp -d "$tasks/roofit.XXXXXXXX")
trap 'rm -r "$work"' EXIT
base=13fa4754e611b6dafe036acd253b5e841ea5b4d2
pr=69784e8243adead44187addc5d2a9c233203d022
if [[ $repo == - ]]; then
    tar xf - -C "$work"
else
    git -C "$repo" archive --prefix=parent/ "$base" math/minuit2 | tar xf - -C "$work"
    git -C "$repo" archive --prefix=draft/ "$pr" math/minuit2 core/testsupport math/smatrix/inc \
        roofit/{roofit,roofitcore}/{inc,src,CMakeLists.txt} roofit/roofitcore/res \
        roofit/multiprocess/{res,src,inc,CMakeLists.txt} roofit/batchcompute/res \
        roofit/roofitcore/test/{test_lib.h,gtest_wrapper.h,testTestStatistics.cxx,TestStatistics/testLikelihoodGradientJob.cxx} |
        tar xf - -C "$work"
    cp "$here/../../../checks/minuit2-limits/narrow.diff" "$work/"
    if [[ ${2:-} == --pack ]]; then
        COPYFILE_DISABLE=1 tar --no-xattrs -C "$work" -cf - parent draft narrow.diff
        exit
    fi
fi
cd "$work"
cp -R draft/math/minuit2 percent-src
(cd percent-src && git apply -p3 --whitespace=error-all "$here/percent.patch")
cp -R draft/math/minuit2 narrow-src
cp parent/math/minuit2/src/MnParameterTransformation.cxx narrow-src/src/
(cd narrow-src && git apply -p3 --whitespace=error-all ../narrow.diff)
echo '8c96159d48386d53814131f10d45171f3bd17023fed8664a29c580ebcdb14d2d  narrow-src/src/MnParameterTransformation.cxx' | sha256sum -c -
if [[ -z ${ROOFIT_ENV:-} ]]; then
    uv venv --python 3.14 env
    uv pip install --no-cache --python env/bin/python 'root==6.42.2a1' numpy==2.5.5
    ROOFIT_ENV="$work/env"
fi
export ROOTSYS="$ROOFIT_ENV/lib/python3.14/site-packages/ROOT"
test -e "$ROOTSYS/lib/libRooFitMultiProcess.so"
mkdir path
ln -s "$(command -v g++)" path/manylinux-gcc-wrapper
export PATH="$work/path:$ROOTSYS/bin:$PATH"
export LD_LIBRARY_PATH="$ROOTSYS/lib:$ROOTSYS/../root.libs${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export ROOT_INCLUDE_PATH="$work/draft/core/testsupport/inc"
root-config --version
g++ --version | head -1
diff -rq parent/math/minuit2/inc/Minuit2 "$ROOTSYS/include/Minuit2"
retry=${ROOFIT_RETRY:-0}
if [[ $retry == 1 ]]; then
    # Compile RooFit and all Minuit2 builds with the same changed header.
    for tree in parent/math/minuit2 draft/math/minuit2 narrow-src percent-src; do
        (cd "$tree" && git apply -p3 --exclude='test/*' --whitespace=error-all \
            "$here/../edm/seed.patch" "$here/../edm/retry.patch")
        grep -q 'seed.State(), 1' "$tree/inc/Minuit2/FunctionMinimum.h"
        grep -q 'const bool retry' "$tree/src/NegativeG2LineSearch.cxx"
    done
    (cd draft && git apply --whitespace=error-all "$here/../edm/roofit.patch")
fi
flags=(-std=c++20 -pthread -O2 -DNDEBUG -I"$ROOTSYS/include" -Idraft/core/testsupport/inc -Idraft/roofit/multiprocess/res)
libs=(-L"$ROOTSYS/lib" -Wl,-rpath-link,"$ROOTSYS/../root.libs" -lRooFit -lRooFitCore -lRooFitMultiProcess
      -lMinuit2 -lTree -lMathCore -lHist -lMatrix -lRIO -lCore -lgtest_main -lgmock -lgtest -pthread -ldl)
full=${ROOFIT_SOURCE:-1}
if [[ $full == 1 ]]; then
    source "$here/roofit-libs.sh"
    build_roofit
fi
tests=draft/roofit/roofitcore/test
g++ "${flags[@]}" "$tests/testTestStatistics.cxx" "${libs[@]}" -o empty
g++ "${flags[@]}" "$tests/TestStatistics/testLikelihoodGradientJob.cxx" \
    draft/core/testsupport/src/TestSupport.cxx "${libs[@]}" -o grad

build() (
    local name=$1 source=$2
    mkdir -p "$name/obj"
    cd "$name"
    ln -s "$work/$source" src
    mapfile -t headers < <(awk '/set\(MINUIT2_HEADERS/{take=1;next}take && /^\)/{exit}take{print $1}' src/CMakeLists.txt)
    rootcling -f G__Minuit2.cxx -s "$PWD/libMinuit2.so" -rml libMinuit2.so -rmf libMinuit2.rootmap \
        -writeEmptyRootPCM -I"$PWD/src/inc" -I"$ROOTSYS/include" "${headers[@]}" src/inc/LinkDef.h
    echo G__Minuit2.cxx > files
    awk '/^    SOURCES/{take=1;next}/DICTIONARY_OPTIONS/{exit}take && $1~/\.cxx$/{print "src/"$1}' src/CMakeLists.txt >> files
    test "$(wc -l < files)" -eq 59
    xargs -P "${JOBS:-4}" -I% bash -c '
        g++ -O3 -std=c++20 -fPIC -pthread -DNDEBUG -DUSE_ROOT_ERROR -Isrc/inc -I"$ROOTSYS/include" \
            -c "$1" -o "obj/$(basename "$1" .cxx).o"' _ % < files
    g++ -Wl,-soname,libMinuit2.so -shared -Wl,--no-undefined -pthread -o libMinuit2.so obj/*.o \
        -L"$ROOTSYS/lib" -lHist -lMatrix -lMathCore -lRIO -lCore
)
check() (
    local variant=$1 test=$2 filter=$3 count=$4 status=0
    export LD_LIBRARY_PATH="$work/$variant:$LD_LIBRARY_PATH"
    ldd "./$test" | grep -F "libMinuit2.so => $work/$variant/" >/dev/null
    if [[ $full == 1 ]]; then
        for lib in RooFit RooFitCore RooFitMultiProcess; do
            ldd "./$test" | grep -F "$work/host/lib$lib.so" >/dev/null
        done
    fi
    local output=$variant/$test.log
    timeout 90s "./$test" --gtest_filter="$filter" > "$output" 2>&1 || status=$?
    echo "$variant $test exit=$status"
    grep -E '^\[ +(PASSED|FAILED) +\] [0-9]|The difference between mu0 and mu1|Which is: 2\.0000' "$output" || true
    if ! grep -Fq "Running $count test" "$output" || (( status > 1 )); then
        tail -20 "$output"
        exit 1
    fi
    if [[ $variant == submitted ]]; then
        # The parallel comparison is platform dependent. The submitted
        # empty-data result is the positive control for this environment.
        if (( status )); then
            grep -Fq '[  FAILED  ] 1 test, listed below:' "$output"
        fi
        if [[ $test == empty ]]; then
            [[ $status == 1 ]] && grep -Fq '2.0000000000000004' "$output" || exit 1
        elif [[ $retry == 1 ]]; then
            test "$status" -eq 0
        elif (( status )); then
            grep -Fq 'The difference between mu0 and mu1' "$output"
        fi
    else
        test "$status" -eq 0
    fi
)
for v in stock submitted narrow percent; do
    case $v in
        stock) build "$v" parent/math/minuit2 ;;
        submitted) build "$v" draft/math/minuit2 ;;
        narrow) build "$v" narrow-src ;;
        percent) build "$v" percent-src ;;
    esac
    if [[ $full == 1 ]]; then
        check "$v" empty '*' 41
        check "$v" grad '*' 100
    else
        check "$v" empty '*EmptyData*' 1
        check "$v" grad '*Gaussian1DAlsoWithLikelihoodJob*' 12
    fi
done
