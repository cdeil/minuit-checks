#!/usr/bin/env bash
# Check zero-diagonal Invert guard against the existing randomized HESSE corpus.
set -euo pipefail
build=$(cd "${1:?standalone master build required}" && pwd)
work=${2:?new scratch directory required}
repo=$(cd "$(dirname "$0")/.." && pwd)
if [[ -f $build/src/math/minuit2/src/MnMatrix.cxx ]]; then
    sources=$build/src
    libs=$build/build/lib
else
    sources=$build/root
    libs=$build/root-build/lib
fi
mkdir "$work"
cp "$sources/math/minuit2/src/MnMatrix.cxx" "$work/MnMatrix.cxx"
python3 - "$repo/patches/root/edm-goal/fits.cxx" "$work" <<'PY'
from pathlib import Path
import sys

original, output_dir = map(Path, sys.argv[1:])
source = original.read_text()
source = source.replace('%.6g %d %.3g', '%a %d %a').replace('%.6g %.6g |', '%a %a |')
anchor = '            std::printf("\\n");'
assert source.count(anchor) == 1
source = source.replace(anchor, '''            for (const auto* result : {&min, &withoutGoal, &withGoal, &defaultLimit, &iminuit}) {
               std::printf(" | %a", result->Fval());
               for (double value : result->UserState().Params())
                  std::printf(" %a", value);
               const auto& state = result->UserState();
               std::printf(" %d", state.HasCovariance());
               if (state.HasCovariance()) {
                  const auto& cov = state.Covariance();
                  for (unsigned i = 0; i < cov.Nrow(); ++i)
                     for (unsigned j = 0; j <= i; ++j)
                        std::printf(" %a", cov(i, j));
               }
            }
''' + anchor)
(output_dir / 'fits.cxx').write_text(source)

source_path = output_dir / 'MnMatrix.cxx'
source = source_path.read_text()
assert source.count('      if (si < 0.)\n') == 1
source_path.write_text(source.replace('      if (si < 0.)\n', '      if (si <= 0.)\n'))
PY
flags=(-std=c++17 -O3 -DNDEBUG -DNO_GOAL -DMATHCORE_STANDALONE -DROOT_Math_VecTypes
       -I"$sources/math/minuit2/inc" -I"$sources/math/mathcore/inc" -I"$sources/core/foundation/inc")
libraries=("$libs/libMinuit2.a" "$libs/libMinuit2Math.a")
c++ "${flags[@]}" "$work/fits.cxx" "${libraries[@]}" -o "$work/base"
c++ "${flags[@]}" -c "$work/MnMatrix.cxx" -o "$work/MnMatrix.o"
c++ "${flags[@]}" "$work/fits.cxx" "$work/MnMatrix.o" "${libraries[@]}" -o "$work/fixed"
for tight in 0 1; do
    "$work/base" 1000 "$tight" > "$work/base-$tight.txt"
    "$work/fixed" 1000 "$tight" > "$work/fixed-$tight.txt"
done
python3 - "$work" <<'PY'
from collections import Counter
from pathlib import Path
import sys

work = Path(sys.argv[1])
for tight in range(2):
    baseline = (work / f"base-{tight}.txt").read_text().splitlines()[2:]
    fixed = (work / f"fixed-{tight}.txt").read_text().splitlines()[2:]
    assert len(baseline) == len(fixed) == 21_000
    changes = Counter()
    valid = Counter()
    for before, after in zip(baseline, fixed, strict=True):
        a, b = before.split('|'), after.split('|')
        assert a[0] == b[0]
        for i, algorithm in enumerate(('MIGRAD', 'HESSE', 'HESSE extra', 'HESSE default', 'iminuit HESSE'), 1):
            flags_before, flags_after = a[i].split(), b[i].split()
            changes[algorithm] += (a[i], a[i + 5]) != (b[i], b[i + 5])
            valid[algorithm] += flags_before[0] == '1'
            changes['valid lost'] += flags_before[0] == '1' and flags_after[0] == '0'
            changes['valid gained'] += flags_before[0] == '0' and flags_after[0] == '1'
    print(f"tight={tight}, records={len(baseline)}, baseline_valid={dict(valid)}, changes={dict(changes)}")
PY
