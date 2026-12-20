#!/usr/bin/env bash
# Build the pinned standalone engine and exercise the same tests before and after the patch.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
repo=${1:-"$HOME/code/oss/root"}
rev=13fa4754e611b6dafe036acd253b5e841ea5b4d2
tasks="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks"
mkdir -p "$tasks"
work=$(mktemp -d "$tasks/contours.XXXXXXXX")
trap 'rm -r "$work"' EXIT
git -C "$repo" archive "$rev" math/minuit2 math/mathcore/{inc,src} core/foundation/inc LICENSE LGPL2_1.txt |
    tar xf - -C "$work"
cd "$work"
testfile=math/minuit2/test/testMinuit2.cxx
git apply --check "$here/contours.patch"
git apply --include="$testfile" "$here/contours.patch"

curl -fsSL --retry 3 https://codeload.github.com/google/googletest/tar.gz/refs/tags/v1.17.0 -o gtest.tar.gz
echo '65fab701d9829d38cb77c14acdc431d2108bfdbf8979e40eb8ae567edf10b27c  gtest.tar.gz' | shasum -a 256 -c -
tar xf gtest.tar.gz
cmake -S googletest-1.17.0 -B gtest -DBUILD_GMOCK=OFF -DINSTALL_GTEST=OFF -DCMAKE_BUILD_TYPE=Release
cmake --build gtest --parallel 3
cmake -S math/minuit2 -B build -DCMAKE_BUILD_TYPE=Release
cxx=("${CXX:-c++}" -std=c++17 -O3 -DNDEBUG -DMATHCORE_STANDALONE -DROOT_Math_VecTypes
    -Imath/minuit2/inc -Imath/mathcore/inc -Icore/foundation/inc)
"${cxx[@]}" -c "$here/probe.cpp" -o probe.o
"${cxx[@]}" -Igoogletest-1.17.0/googletest/include -c "$testfile" -o tests.o
cross=math/minuit2/src/MnFunctionCross.cxx
contour=math/minuit2/src/MnContours.cxx
cp "$cross" original-cross
cp "$contour" original-contour
for stage in stock midpoint verify geometry patched; do
    cp original-cross "$cross"
    cp original-contour "$contour"
    case $stage in
        midpoint) sed 's/return MnCross(aopt, min0.UserState(), nfcn);/return MnCross(npar == 2 ? 0. : aopt, min0.UserState(), nfcn);/' original-cross > "$cross" ;;
        verify) git apply --include="$cross" "$here/contours.patch" ;;
        geometry) git apply --include="$contour" "$here/contours.patch" ;;
        patched) git apply --exclude="$testfile" "$here/contours.patch" ;;
    esac
    # Two variants can finish in the same timestamp tick on macOS Make.
    rm -f build/lib/libMinuit2.a build/src/CMakeFiles/Minuit2.dir/{MnContours,MnFunctionCross}.cxx.o
    cmake --build build --parallel 4 --target Minuit2
    "${cxx[@]}" tests.o build/lib/libMinuit2{,Math}.a gtest/lib/libgtest{_main,}.a -pthread -o tests
    "${cxx[@]}" probe.o build/lib/libMinuit2{,Math}.a -o probe
    if [[ $stage == stock ]]; then
        if ./tests > stock-tests.log; then
            echo 'Expected the new regressions to fail on stock' >&2
            exit 1
        fi
        grep -F '[  FAILED  ] Minuit2.ProfiledContourVertices' stock-tests.log
        grep -F '[  FAILED  ] Minuit2.ContourCrossingChecksFirstPrediction' stock-tests.log
        grep -F '[  PASSED  ] 11 tests.' stock-tests.log
    elif [[ $stage == patched ]]; then
        ./tests
    fi
    ./probe > "$stage.txt"
    echo "$stage"
    if [[ $stage == stock || $stage == patched ]]; then head -29 "$stage.txt"; fi
done

python3 - <<'PY'
from csv import DictReader


def scores(path):
    with open(path) as stream:
        return {(r["case"], int(r["n"])): r for r in DictReader(stream, delimiter=" ")}


def passes(row):
    return row["got"] == row["n"] and row["bad"] == row["outside"] == "0"


before, after = scores("stock.txt"), scores("patched.txt")
assert before.keys() == after.keys()
assert before["circle", 64]["bad_untried"] == "24"
assert passes(after["circle", 64])
assert float(after["circle", 64]["worst"]) < 1e-7
grid = [key for key in before if key[0].startswith(("free_", "box_"))]
good = {key for key in grid if passes(before[key])}
print("variant passing gained lost calls area64 area128")
for stage in ("stock", "midpoint", "verify", "geometry", "patched"):
    rows = scores(stage + ".txt")
    assert rows.keys() == before.keys()
    passed = {key for key in grid if passes(rows[key])}
    print(stage, len(passed), len(passed - good), len(good - passed),
          sum(int(rows[key]["calls"]) for key in grid),
          rows["circle", 64]["area"], rows["circle", 128]["area"])
for prefix, total in [("free_", 672), ("box_", 336)]:
    cases = [key for key in before if key[0].startswith(prefix)]
    assert len(cases) == total
    old = {key for key in cases if passes(before[key])}
    new = {key for key in cases if passes(after[key])}
    print(prefix, len(old), "->", len(new), "of", total, "complete and within 1%")
    print("New failures:", sorted(old - new))
PY
