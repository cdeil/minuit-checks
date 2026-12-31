#!/usr/bin/env bash
# Isolate two pre-existing accounting paths without changing fit coordinates.
set -euo pipefail
cd "$(dirname "$0")"
base=${MINUIT_BASE:-"$PWD/standalone"}
root=${ROOT_REPO:-"$HOME/code/oss/root"}
cxx=${CXX:-c++}
py=${PYTHON:-python3}
unset MINUIT_CONTINUATION_MODE MINUIT_CONTINUATION_LOG
mkdir -p count-audit
for source in MnContours VariableMetricBuilder; do
    git -C "$root" show "5a24534344:math/minuit2/src/$source.cxx" > "count-audit/$source.cxx"
done
"$py" -B - <<'PY'
from pathlib import Path
p = Path("count-audit/MnContours.cxx")
text = p.read_text()
old = "      MnCross crossResult = cross1(vpar, vmid, vdir, toler, maxcalls);"
assert text.count(old) == 1
p.write_text(text.replace(old, old + "\n      nfcn += crossResult.NFcn();"))
p = Path("count-audit/VariableMetricBuilder.cxx")
text = p.read_text()
old = '         print.Warn("Edm is NaN; stop iterations");\n         AddResult(result, s0);'
assert text.count(old) == 1
new = '         print.Warn("Edm is NaN; stop iterations");\n' + \
      '         AddResult(result, MinimumState(s0.Parameters(), s0.Error(), s0.Gradient(), s0.Edm(), fcn.NumOfCalls()));'
p.write_text(text.replace(old, new))
PY
flags=(-std=c++17 -O2 -fPIC -DMATHCORE_STANDALONE -DROOT_Math_VecTypes
    -I"$base/bin/base/inc" -I"$base/base/math/mathcore/inc" -I"$base/base/core/foundation/inc")
libs=("$base/bin/base/lib/libMinuit2.a" "$base/bin/base/lib/libMinuit2Math.a" -pthread)
case $(uname -s) in
    Darwin) module_flags=(-bundle -undefined dynamic_lookup) ;;
    Linux) module_flags=(-shared) ;;
    *) exit 2 ;;
esac
pyincludes=("-I$("$py" -c 'import sysconfig; print(sysconfig.get_path("include"))')")
for source in MnContours VariableMetricBuilder; do
    "$cxx" "${flags[@]}" -c "count-audit/$source.cxx" -o "count-audit/$source.o"
done
"$cxx" "${flags[@]}" "${pyincludes[@]}" "${module_flags[@]}" trialmodule.cxx MnMinos.o \
    count-audit/{MnContours,VariableMetricBuilder}.o "${libs[@]}" \
    -o "count-audit/_trial$("$py" -c 'import sysconfig; print(sysconfig.get_config_var("EXT_SUFFIX"))')"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
"$py" -B likeness.py --first 668 --count 1 --kinds poisson > count-audit/poisson-baseline.jsonl
"$py" -B -c 'import sys; sys.path.insert(0,"./count-audit"); import likeness; likeness.main()' \
    --first 668 --count 1 --kinds poisson > count-audit/poisson-accounted.jsonl
MINUIT_CONTINUATION_MODE=scaled-stop "$py" -B nearby_contours.py > count-audit/two-bin-baseline.jsonl
MINUIT_CONTINUATION_MODE=scaled-stop "$py" -B -c 'import sys; sys.path.insert(0,"./count-audit"); import nearby_contours; nearby_contours.main()' \
    > count-audit/two-bin-accounted.jsonl
"$py" -B - <<'PY'
import json
from pathlib import Path
directory = Path("count-audit")
for name in ("baseline", "accounted"):
    poisson, *_ = [json.loads(row) for row in (directory / f"poisson-{name}.jsonl").read_text().splitlines()]
    binomial, *_ = [json.loads(row) for row in (directory / f"two-bin-{name}.jsonl").read_text().splitlines()]
    print(name, "Poisson 668 width:", poisson[4][3])
    print(name, "bounded two-bin contour calls:", binomial[4])
PY
