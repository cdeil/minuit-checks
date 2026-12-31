#!/usr/bin/env bash
set -euo pipefail

data=${MINUIT_CHECKS_DATA:-"$HOME/data/minuit-checks"}
baseline=${1:-"$data/tasks/minuit2-validation"}
trials=${2:-"$data/tasks/profile-tail-1231"}
source_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
candidate=${3:-bracket-limit-hit}
source_tree=${MINUIT2_SOURCE:-"$baseline/base"}
build=${MINUIT2_BUILD:-"$baseline/bin/base"}
source=math/minuit2/src/MnFunctionCross.cxx
mkdir -p "$trials/variant/$(dirname "$source")"
cp "$source_tree/$source" "$trials/variant/$source"
(cd "$trials/variant" && git apply --whitespace=error --include="$source" "$source_dir/../$candidate.patch")
python3 - "$trials/variant/$source" "$trials/trace.cxx" <<'PY'
import pathlib
import sys

source = pathlib.Path(sys.argv[1]).read_text()
if "const double noise = " in source:
    anchor = "            return MnCross(aopt, min2.UserState(), nfcn);"
    body = "            MinosLinearProfileHit(pdir.front() > 0.);\n" + anchor
else:
    anchor = """          prec.Eps() * std::abs(aim) < tlf)
         return MnCross(aopt, min2.UserState(), nfcn);"""
    body = """          prec.Eps() * std::abs(aim) < tlf) {
         MinosLinearProfileHit(pdir.front() > 0.);
         return MnCross(aopt, min2.UserState(), nfcn);
      }"""
assert source.count(anchor) == 1
pathlib.Path(sys.argv[2]).write_text('extern "C" void MinosLinearProfileHit(bool);\n' + source.replace(anchor, body))
PY

flags=(-std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes
    -I"$build/inc" -I"$source_tree/math/minuit2/inc" -I"$source_tree/math/mathcore/inc" -I"$source_tree/core/foundation/inc")
libs=("$build/lib/libMinuit2.a" "$build/lib/libMinuit2Math.a" -pthread)
"${CXX:-c++}" "${flags[@]}" -c "$source_dir/profile.cxx" -o "$trials/profile.o"
# Build both crossing objects with the same compiler and flags.
"${CXX:-c++}" "${flags[@]}" -c "$source_tree/$source" -o "$trials/base.o"
"${CXX:-c++}" "${flags[@]}" -c "$trials/variant/$source" -o "$trials/hit.o"
"${CXX:-c++}" "${flags[@]}" -c "$trials/trace.cxx" -o "$trials/trace.o"
for variant in base hit trace; do
    "${CXX:-c++}" "$trials/profile.o" "$trials/$variant.o" "${libs[@]}" -o "$trials/$variant"
    "$trials/$variant" > "$trials/$variant.tsv"
done
python3 "$source_dir/compare.py" "$trials"
