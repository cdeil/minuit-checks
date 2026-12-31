#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
path_dir=${MINUIT_SCALED_PATH:?set MINUIT_SCALED_PATH to an existing scaled-path standalone build}
py=${PYTHON:?set PYTHON to the likelihood replay Python}
base="$path_dir/standalone"
trial_source=${TRIAL_SOURCE:-"$path_dir/trialmodule.cxx"}
objects=("${MINOS_OBJECT:-$path_dir/MnMinos.o}")

"$py" -B adapt_binding.py "$trial_source"
flags=(-std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes
    -I"$base/bin/base/inc" -I"$base/base/math/mathcore/inc" -I"$base/base/core/foundation/inc")
case $(uname -s) in
    Darwin) module_flags=(-bundle -undefined dynamic_lookup) ;;
    Linux) module_flags=(-shared) ;;
    *) exit 2 ;;
esac
pyinc=$("$py" -B -c 'import sysconfig; print(sysconfig.get_path("include"))')
suffix=$("$py" -B -c 'import sysconfig; print(sysconfig.get_config_var("EXT_SUFFIX"))')
"${CXX:-c++}" "${flags[@]}" -fPIC "-I$pyinc" "${module_flags[@]}" \
    polishmodule.cxx "${objects[@]}" "$base/bin/base/lib/libMinuit2.a" \
    "$base/bin/base/lib/libMinuit2Math.a" -pthread -o "_polish$suffix"
