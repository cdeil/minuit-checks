#!/usr/bin/env bash
# build.sh PROGRAM STANDALONE_BUILD ROOT_SOURCE: build conditions.cxx or threads.cxx, in the current directory
# STANDALONE_BUILD is bin/<variant> of ../../root/validation-1231/check.sh, with inc/ and lib/.
# Set TSAN=1 for ThreadSanitizer, then the library has to be built with -fsanitize=thread, too.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); p=$1; b=$2; s=$3
c++ -std=c++17 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes -O1 -g ${TSAN:+-fsanitize=thread} \
   -I"$b/inc" -I"$s/math/mathcore/inc" -I"$s/core/foundation/inc" \
   "$here/$p.cxx" "$b/lib/libMinuit2.a" "$b/lib/libMinuit2Math.a" -pthread -o "$p"
