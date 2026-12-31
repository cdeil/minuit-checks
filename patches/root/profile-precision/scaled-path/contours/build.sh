#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
base=${MINUIT_BASE:?}
root=${ROOT_REPO:-"$HOME/code/oss/root"}
path_dir=${MINUIT_SCALED_PATH:?}
py=${PYTHON:-python3}
cxx=${CXX:-c++}
for file in MnContours MnFunctionCross; do
    git -C "$root" show "5a24534344:math/minuit2/src/$file.cxx" > "$file.pinned.cxx"
done
cp "$path_dir/MnMinos.trial.cxx" MnMinos.trial.cxx
cp "$path_dir/continuation.hxx" continuation.hxx
cp "$path_dir/trialmodule.cxx" trialmodule.pinned.cxx
"$py" -B prepare.py
flags=(-std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes
    -I"$base/bin/base/inc" -I"$base/base/math/mathcore/inc" -I"$base/base/core/foundation/inc")
libs=("$base/bin/base/lib/libMinuit2.a" "$base/bin/base/lib/libMinuit2Math.a" -pthread)
case $(uname -s) in
    Darwin) module_flags=(-bundle -undefined dynamic_lookup) ;;
    Linux) module_flags=(-shared) ;;
    *) echo "Unsupported platform" >&2; exit 2 ;;
esac
pyinc=$("$py" -c 'import sysconfig; print(sysconfig.get_path("include"))')
suffix=$("$py" -c 'import sysconfig; print(sysconfig.get_config_var("EXT_SUFFIX"))')
"$cxx" "${flags[@]}" -fPIC -c replacements.cxx -o replacements.o
"$cxx" "${flags[@]}" -fPIC -I"$pyinc" "${module_flags[@]}" \
    trialmodule.cxx replacements.o "${libs[@]}" -o "_trial$suffix"
