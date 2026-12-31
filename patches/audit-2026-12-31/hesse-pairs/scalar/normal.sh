#!/bin/bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
cd "${MINUIT_BASE:?Set MINUIT_BASE}"
v=${VALIDATION_SCRIPTS:?Set VALIDATION_SCRIPTS to the validation-1231 directory}
py=${PYTHON:-python3}
for name in "$@"; do
 d=bin/stencil-$name
 mkdir -p "$d/lib"
 [[ -d "$d/inc" ]] || ln -s ../base/inc "$d/inc"
 cp bin/base/lib/*.a "$d/lib/"
 cp "$here/$name.o" "$d/MnHesse.cxx.o"
 ar rcs "$d/lib/libMinuit2.a" "$d/MnHesse.cxx.o"
 test "$(ar -t "$d/lib/libMinuit2.a" | grep -c 'MnHesse.cxx.o')" -eq 1
done
"$py" -B "$v"/precise.py --jobs 2 "${@/#/stencil-}"
