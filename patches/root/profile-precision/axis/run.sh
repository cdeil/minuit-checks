#!/usr/bin/env bash
# Run in the standalone validation scratch directory. The Python extension needs PIC.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
export MINUIT_RESEARCH=$(cd "$src/.." && pwd)
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
p=${PYTHON:-python3}
base=${MINUIT_BASE:-"$PWD"}
out=${1:-"$PWD/axis-study"}
mkdir -p "$out"
out=$(cd "$out" && pwd)
source_dir="$base/base/math/minuit2"
"$p" -B "$src/generate.py" "$source_dir" "$MINUIT_RESEARCH/scaled-path/trialmodule.cxx" "$out"
inc=$("$p" -B -c 'import sysconfig; print(sysconfig.get_path("include"))')
suffix=$("$p" -B -c 'import sysconfig; print(sysconfig.get_config_var("EXT_SUFFIX"))')
case $(uname -s) in
    Darwin) module_flags=(-bundle -undefined dynamic_lookup) ;;
    Linux) module_flags=(-shared) ;;
    *) exit 2 ;;
esac
flags=(-std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes
    -I"$base/base/math/mathcore/inc" -I"$base/base/core/foundation/inc")
lib=$base/bin/base/lib
"${CXX:-c++}" "${flags[@]}" -fPIC "-I$inc" -I"$src" -I"$source_dir/inc" -I"$source_dir/src"     "${module_flags[@]}" "$out/binding.cxx" "$out/contours.cxx"     "$lib/libMinuit2.a" "$lib/libMinuit2Math.a" -pthread -o "$out/_trial$suffix"
for variant in base lower-axis-level axis-three axis-ten; do
    lib=bin/$variant/lib
    "${CXX:-c++}" "${flags[@]}" -I"bin/$variant/inc" -ffp-contract=off "$src/minimal.cxx"         "$lib/libMinuit2.a" "$lib/libMinuit2Math.a" -pthread -o "$out/$variant"
    if [[ $variant == base ]]; then "$out/$variant"; else "$out/$variant" empty; fi
done
export PYTHONPATH=$out:$MINUIT_RESEARCH/scaled-path
"$p" -B "$src/probe_controls.py"
"$p" -B "$src/panel.py" --count "${COUNT:-400}" --likelihoods "${LIKELIHOODS:-400}" > "$out/study.txt"
grep '^counts ' "$out/study.txt"
