#!/usr/bin/env bash
# Run with a ROOT build at 5a24534344. Only the test translation units change.
set -euo pipefail
ulimit -c 0
src=$(cd "$(dirname "$0")" && pwd)
repo=${ROOT_REPO:-$HOME/code/oss/root}
export ROOTSYS=$(cd "${ROOTSYS:?Set ROOTSYS to the ROOT build}" && pwd)
out=${1:-"${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/weighted-input"}
mkdir -p "$out"
cd "$out"
for name in base fixed; do
    mkdir -p "$name"
    git -C "$repo" archive 5a24534344 math/mathcore/inc/Fit/UnBinData.h math/mathcore/test/testFitter.cxx | tar -xf - -C "$name"
done
cmp base/math/mathcore/inc/Fit/UnBinData.h "$ROOTSYS/include/Fit/UnBinData.h"
(cd fixed && git apply --whitespace=error -) <"$src/weighted-one-dim.patch"
compile() {
    local header=$1 file=$2 name=$3
    shift 3
    "${CXX:-c++}" -I"$header/math/mathcore/inc" $("$ROOTSYS/bin/root-config" --cflags) -O2 "$@" "$src/$file.cxx" \
        -L"$ROOTSYS/lib" -Wl,-rpath,"$ROOTSYS/lib" -lCore -lMathCore -lMinuit2 -o "$name"
}
export DYLD_LIBRARY_PATH="$ROOTSYS/lib" LD_LIBRARY_PATH="$ROOTSYS/lib"
for header in base fixed; do
    compile "$header" constructors "constructors-$header" -UNDEBUG
    compile "$header" locations "release-$header" -DNDEBUG
    "./release-$header" >"release-$header.txt"
done
compile fixed locations debug-fixed -UNDEBUG
./debug-fixed >debug-fixed.txt
python3 "$src/check.py"
