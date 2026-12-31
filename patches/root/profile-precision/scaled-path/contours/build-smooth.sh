#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
base=${MINUIT_BASE:?}
research=${MINUIT_RESEARCH:?}
cxx=${CXX:-c++}
"$cxx" -std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
    -I"$base/bin/base/inc" -I"$base/base/math/mathcore/inc" -I"$base/base/core/foundation/inc" \
    "$research/smooth/probe.cxx" replacements.o "$base/bin/base/lib/libMinuit2.a" \
    "$base/bin/base/lib/libMinuit2Math.a" -pthread -o smooth
