#!/usr/bin/env bash
# Run with Emscripten 6.0.0 on PATH. Pass --native to build only the host probes.
set -euo pipefail
repo="${1:?Usage: build.sh path/to/root [--native]}"
here=$(cd "$(dirname "$0")" && pwd)
base="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks"
mkdir -p "$base"
work=$(mktemp -d "$base/precision.XXXXXXXX")
trap 'rm -r "$work"' EXIT
revision=69784e8243adead44187addc5d2a9c233203d022
git -C "$repo" archive "$revision" math/minuit2/{inc/Minuit2,src/MnMachinePrecision.cxx,src/MnParameterTransformation.cxx} |
    tar xf - -C "$work"
dir="$work/math/minuit2"
files=(-std=c++17 -Os -DNDEBUG -I"$dir/inc" "$here/precision.cpp"
    "$dir/src/MnMachinePrecision.cxx" "$dir/src/MnParameterTransformation.cxx")
"${CXX:-c++}" "${files[@]}" -o "$work/native"
"$work/native"
if [[ ${2:-} != --native ]]; then
    em++ "${files[@]}" -Oz -flto --no-entry -sEXPORTED_FUNCTIONS=_bits,_convert \
        -sSTANDALONE_WASM -sFILESYSTEM=0 -o "$work/precision.wasm"
    node "$here/verify.mjs" "$work/precision.wasm"
    install -m 644 "$work/precision.wasm" "$here/../../../docs/wasm/precision.wasm"
fi
