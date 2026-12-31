#!/usr/bin/env bash
set -euo pipefail

data=${MINUIT_CHECKS_DATA:-"$HOME/data/minuit-checks"}
baseline=${1:-"$data/tasks/minuit2-validation"}
trials=${2:-"$data/tasks/affine-precision-1231"}
source_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source_tree=${MINUIT2_SOURCE:-"$baseline/base"}
build=${MINUIT2_BUILD:-"$baseline/bin/base"}
source=math/minuit2/src/MnFunctionCross.cxx

mkdir -p "$trials/variant/$(dirname "$source")"
cp "$source_tree/$source" "$trials/variant/$source"
(cd "$trials/variant" && git apply --whitespace=error --include="$source" "$source_dir/../linear-profile-hit.patch")
python3 - "$trials/variant/$source" "$trials/amplitude-guard.cxx" <<'PY'
import pathlib
import sys

source = pathlib.Path(sys.argv[1]).read_text()
anchor = "prec.Eps() * std::abs(aim) < tlf"
guard = (
    "std::max(prec.Eps(), std::numeric_limits<double>::epsilon()) *\n"
    "              std::max({std::abs(aim), std::abs(fFval), up}) < tlf"
)
assert source.count(anchor) == 1
pathlib.Path(sys.argv[2]).write_text("#include <algorithm>\n#include <limits>\n" + source.replace(anchor, guard))
PY

flags=(-std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes
    -I"$build/inc" -I"$source_tree/math/minuit2/inc" -I"$source_tree/math/mathcore/inc" -I"$source_tree/core/foundation/inc")
libs=("$build/lib/libMinuit2.a" "$build/lib/libMinuit2Math.a" -pthread)
"${CXX:-c++}" "${flags[@]}" -c "$source_dir/profile.cxx" -o "$trials/profile.o"
"${CXX:-c++}" "${flags[@]}" -c "$source_tree/$source" -o "$trials/base.o"
"${CXX:-c++}" "${flags[@]}" -c "$trials/variant/$source" -o "$trials/linear-profile-hit.o"
"${CXX:-c++}" "${flags[@]}" -c "$trials/amplitude-guard.cxx" -o "$trials/amplitude-guard.o"
cp "$source_tree/$source" "$trials/variant/$source"
(cd "$trials/variant" && git apply --whitespace=error --include="$source" "$source_dir/../bracket-limit-hit.patch")
"${CXX:-c++}" "${flags[@]}" -c "$trials/variant/$source" -o "$trials/bracket-limit-hit.o"
for variant in base linear-profile-hit amplitude-guard bracket-limit-hit; do
    "${CXX:-c++}" "$trials/profile.o" "$trials/$variant.o" "${libs[@]}" -o "$trials/$variant"
    printf '\n%s\n' "$variant"
    "$trials/$variant"
done
