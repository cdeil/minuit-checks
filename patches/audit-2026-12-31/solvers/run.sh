#!/usr/bin/env bash
set -euo pipefail

suite=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
root=$(cd "$1" && pwd)
build=$(cd "$2" && pwd)
mkdir -p "$3"
out=$(cd "$3" && pwd)
cxx=${CXX:-c++}
flags=(-std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes
      "-I$build/inc" "-I$root/math/mathcore/inc" "-I$root/core/foundation/inc")
libs=("$build/lib/libMinuit2.a" "$build/lib/libMinuit2Math.a" -pthread)

src="$out/math/minuit2/src"
test="$out/math/minuit2/test"
mkdir -p "$src" "$test"
cp "$root/math/minuit2/src/"{CombinedMinimumBuilder,MnLineSearch,FumiliBuilder,SimplexBuilder}.cxx "$src/"
cp "$root/math/minuit2/test/testMinuit2.cxx" "$test/testMinuit2.cxx"
for label in combined-budget line-search-zero-baseline fumili-scaled-dogleg simplex-flat-extrapolation; do
   patch -s -d "$out" -p1 < "$suite/$label.patch"
done

"$cxx" "${flags[@]}" "$suite/campaign.cxx" "${libs[@]}" -o "$out/campaign-base"
"$out/campaign-base" lines > "$out/lines-base.csv"
for i in 0 1; do
   "$out/campaign-base" combined "$i" > "$out/combined-base-$i.csv"
   "$out/campaign-base" fumili "$i" > "$out/fumili-base-$i.csv"
done

"$cxx" "${flags[@]}" "$suite/campaign.cxx" "$src/MnLineSearch.cxx" "${libs[@]}" -o "$out/campaign-lines"
"$out/campaign-lines" lines > "$out/lines-fixed.csv"
python3 "$suite/summarize.py" lines "$out/lines-base.csv" "$out/lines-fixed.csv"

"$cxx" "${flags[@]}" "$suite/campaign.cxx" "$src/CombinedMinimumBuilder.cxx" "${libs[@]}" -o "$out/campaign-combined"
"$cxx" "${flags[@]}" "$suite/campaign.cxx" "$src/FumiliBuilder.cxx" "${libs[@]}" -o "$out/campaign-fumili"
for i in 0 1; do
   "$out/campaign-combined" combined "$i" > "$out/combined-fixed-$i.csv"
   "$out/campaign-fumili" fumili "$i" > "$out/fumili-fixed-$i.csv"
   python3 "$suite/summarize.py" combined "$out/combined-base-$i.csv" "$out/combined-fixed-$i.csv"
   python3 "$suite/summarize.py" fumili "$out/fumili-base-$i.csv" "$out/fumili-fixed-$i.csv"
done

"$cxx" "${flags[@]}" "$suite/simplex.cxx" "${libs[@]}" -o "$out/simplex-base"
"$cxx" "${flags[@]}" "$suite/simplex.cxx" "$src/SimplexBuilder.cxx" "${libs[@]}" -o "$out/simplex-fixed"
for mode in historical independent small flat; do
   "$out/simplex-base" "$mode" > "$out/simplex-base-$mode.txt"
   "$out/simplex-fixed" "$mode" > "$out/simplex-fixed-$mode.txt"
done
for mode in historical independent small; do
   diff -u "$out/simplex-base-$mode.txt" "$out/simplex-fixed-$mode.txt"
done

"$cxx" "${flags[@]}" "$suite/observations.cxx" "${libs[@]}" -o "$out/observations-base"
"$out/observations-base" > "$out/observations-base.txt"
"$cxx" "${flags[@]}" "$suite/observations.cxx" "$src/CombinedMinimumBuilder.cxx" "${libs[@]}" -o "$out/observations-combined"
"$out/observations-combined" > "$out/observations-combined.txt"
diff -u "$out/observations-base.txt" "$out/observations-combined.txt"

if (( $# == 5 )); then
   # Apply the supplemental accounting fixes on top of the numerical patches for the unit tests.
   for label in combined-fallback-calls fumili-exit-calls; do
      patch -s -d "$out" -p1 < "$suite/$label.patch"
   done
   gtest_flags=("-I$4")
   gtest_libs=("$5/libgtest_main.a" "$5/libgtest.a")
   filter=Minuit2.CombinedKeepsMigradWhenBudgetIsExhausted:Minuit2.LineSearchCanBacktrackFromZeroFunctionValue:Minuit2.FumiliScaledDoglegUsesScaledRadius:Minuit2.SimplexNeverExtrapolatesWithIndeterminateCurvature:Minuit2.CombinedCountsFailedMigradRetry:Minuit2.FumiliCountsLastLineSearch
   "$cxx" "${flags[@]}" "${gtest_flags[@]}" -c "$test/testMinuit2.cxx" -o "$out/testMinuit2.o"
   "$cxx" "$out/testMinuit2.o" "${libs[@]}" "${gtest_libs[@]}" -o "$out/gtest-base"
   "$cxx" "${flags[@]}" "$out/testMinuit2.o" "$src/"*.cxx "${libs[@]}" "${gtest_libs[@]}" -o "$out/gtest-fixed"
   if "$out/gtest-base" --gtest_filter="$filter" > "$out/gtest-base.txt"; then
      echo "Expected the baseline to fail the new regression tests."
      exit 1
   fi
   test "$(grep -c '^\[  FAILED  \] Minuit2\.' "$out/gtest-base.txt")" -eq 12
   "$out/gtest-fixed" --gtest_filter="$filter" > "$out/gtest-fixed.txt"
   tail -4 "$out/gtest-fixed.txt"
fi
