#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
link=(-shared)
if [[ $(uname) == Darwin ]];then link=(-bundle -undefined dynamic_lookup); fi
base="$MINUIT_SCALED_PATH/standalone"
"$PYTHON" -B configure.py "$MINUIT_SCALED_PATH"
flags=(-std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes
    -I"$base/bin/base/inc" -I"$base/base/math/mathcore/inc" -I"$base/base/core/foundation/inc"
    -I"$base/base/math/minuit2/src")
pyinc=$("$PYTHON" -B -c 'import sysconfig; print(sysconfig.get_path("include"))')
suffix=$("$PYTHON" -B -c 'import sysconfig; print(sysconfig.get_config_var("EXT_SUFFIX"))')
"${CXX:-c++}" "${flags[@]}" -fPIC "-I$pyinc" "${link[@]}" \
    nativemodule.cxx numerical.cxx hesse.cxx builder.cxx "$MINUIT_SCALED_PATH/contours/replacements.o" \
    "$base/bin/base/lib/libMinuit2.a" "$base/bin/base/lib/libMinuit2Math.a" -pthread -o "_native$suffix"
