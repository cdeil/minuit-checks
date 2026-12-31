#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
base=${MINUIT_BASE:-"$PWD/standalone"}
root=${ROOT_REPO:-"$HOME/code/oss/root"}
research=${MINUIT_RESEARCH:-"$HOME/code/projects/minuit-checks/patches/root/profile-precision"}
cxx=${CXX:-c++}
git -C "$root" show 5a24534344:math/minuit2/src/MnMinos.cxx > MnMinos.baseline.cxx
"${PYTHON:-python3}" -B - <<'PY'
from pathlib import Path
src = Path("MnMinos.baseline.cxx").read_text()
line = '   MnCross aopt = cross(para, xmid, xdir, toler, maxcalls);'
assert src.count(line) == 1
modified = line + """
   if (auto result = ContinuationTrial::Recover(fFCN, fMinimum, aopt, par, direction, err, maxcalls))
      aopt = *result;
"""
Path("MnMinos.trial.cxx").write_text('#include "continuation.hxx"\n' + src.replace(line, modified))
PY
flags=(-std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes
    -I"$base/bin/base/inc" -I"$base/base/math/mathcore/inc" -I"$base/base/core/foundation/inc")
libs=("$base/bin/base/lib/libMinuit2.a" "$base/bin/base/lib/libMinuit2Math.a" -pthread)
"$cxx" "${flags[@]}" -fPIC -c MnMinos.trial.cxx -o MnMinos.o
compile() {
    local src=$1 out=$2
    "$cxx" "${flags[@]}" "$src" MnMinos.o "${libs[@]}" -o "$out"
}
compile "$research/smooth/probe.cxx" smooth
compile "$research/call-budget.cxx" budgets
compile convex-shoulder.cxx convex-shoulder
compile "$research/hidden/hidden-well.cxx" hidden
compile "$research/curvature/two-wells.cxx" wells
compile "$research/independent/shoulder-grid.cxx" shoulders
compile "$research/independent/correlated-grid.cxx" correlated
compile "$research/oblique-wells.cxx" oblique
if [[ -f trialmodule.cxx && ${SKIP_PYTHON:-0} != 1 ]]; then
    py=${PYTHON:-python3}
    pyincludes=("-I$("$py" -c 'import sysconfig; print(sysconfig.get_path("include"))')")
    case $(uname -s) in
        Darwin) module_flags=(-bundle -undefined dynamic_lookup) ;;
        Linux) module_flags=(-shared) ;;
        *) echo "Unsupported platform for the Python trial module" >&2; exit 2 ;;
    esac
    "$cxx" "${flags[@]}" -fPIC "${pyincludes[@]}" "${module_flags[@]}" \
        trialmodule.cxx MnMinos.o "${libs[@]}" -o "_trial$("$py" -c 'import sysconfig; print(sysconfig.get_config_var("EXT_SUFFIX"))')"
fi
