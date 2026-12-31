#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
build_dir=${MINUIT_SCALED_PATH:?}
base="$build_dir/standalone"
cxx=${CXX:-c++}
py=${PYTHON:-python3}
flags=(-std=c++17 -O2 -fPIC -DMATHCORE_STANDALONE -DROOT_Math_VecTypes
    -I"$base/bin/base/inc" -I"$base/base/math/mathcore/inc" -I"$base/base/core/foundation/inc")
case $(uname -s) in
    Darwin) module_flags=(-bundle -undefined dynamic_lookup) ;;
    Linux) module_flags=(-shared) ;;
    *) exit 2 ;;
esac
libs=("$base/bin/base/lib/libMinuit2.a" "$base/bin/base/lib/libMinuit2Math.a" -pthread)
"$py" -B instrument.py "$base"
"$cxx" "${flags[@]}" -c MnMinos.instrumented.cxx -o MnMinos.o
"$cxx" "${flags[@]}" -c MnFunctionCross.instrumented.cxx -o MnFunctionCross.o
"$cxx" "${flags[@]}" oblique-instrumented.cxx MnMinos.o MnFunctionCross.o "${libs[@]}" -o oblique
"$cxx" "${flags[@]}" -I"$("$py" -c 'import sysconfig; print(sysconfig.get_path("include"))')" \
    "${module_flags[@]}" trialmodule.cxx MnMinos.o MnFunctionCross.o "${libs[@]}" \
    -o "_trial$("$py" -c 'import sysconfig; print(sysconfig.get_config_var("EXT_SUFFIX"))')"
