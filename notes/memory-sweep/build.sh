#!/usr/bin/env bash
# Build Minuit2 with AddressSanitizer and UndefinedBehaviorSanitizer and run programs of this folder.
# usage: build.sh TREE NAME...    TREE has math/minuit2, for example SCRATCH/base made by ../../validation/prepare.sh
# Set SAN=thread for threads.cxx. EXTRA names one more source file of the tree, ARGS the arguments of the program.
# Build output goes to ./san-build-... in the current directory.
set -euo pipefail
tree=$(cd "${1:?TREE}" && pwd); shift
here=$(cd "$(dirname "$0")" && pwd)
san=${SAN:-address,undefined}
flags="-DNDEBUG -O1 -g -fno-omit-frame-pointer -fsanitize=$san"
out=san-build-${san//,/-}
cmake -S "$tree/math/minuit2" -B "$out" -G Ninja -DCMAKE_BUILD_TYPE=None -DCMAKE_CXX_FLAGS="$flags" > "$out.log"
cmake --build "$out" -j "${JOBS:-4}" >> "$out.log" 2>&1
for name in "$@"; do
    name=${name%.cxx}
    c++ -std=c++17 $flags -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
        -I"$tree/math/minuit2/inc" -I"$tree/math/mathcore/inc" -I"$tree/core/foundation/inc" \
        "$here/$name.cxx" ${EXTRA:+"$tree/$EXTRA"} "$out"/lib/libMinuit2.a "$out"/lib/libMinuit2Math.a -pthread -o "$out/$name"
    echo "== $name"
    set +e
    UBSAN_OPTIONS=print_stacktrace=1 "$out/$name" ${ARGS:-} > "$out/$name.log" 2>&1
    echo "exit status $?"
    set -e
    grep -E "runtime error|ERROR: (Address|Thread)|SUMMARY:|WARNING: ThreadSanitizer|RESULT" "$out/$name.log" | head -5 | cut -c1-200 || true
done
