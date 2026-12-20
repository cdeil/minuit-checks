#!/usr/bin/env bash
# Requires Emscripten on PATH, CMake, Ninja, curl and shasum.
set -euo pipefail
cd "$(dirname "$0")"
out="$PWD/../../../docs/wasm"
cache="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks"
mkdir -p "$cache" "$out/licenses/goofit"
temp=$(mktemp -d "$cache/goofit.XXXXXXXX")
trap 'rm -r "$temp"' EXIT
revision=035820a70b41c3e29dafa1ea564b884b56ef0599
curl --retry 3 -fsSL "https://codeload.github.com/GooFit/Minuit2/tar.gz/$revision" -o "$temp/src.tar.gz"
echo "fe1ca937729b7cb02508ea0850f85999b5e33188bc49772e5f9232bbfc125c97  $temp/src.tar.gz" | shasum -a 256 -c -
mkdir "$temp/goo"
tar xf "$temp/src.tar.gz" -C "$temp/goo" --strip-components=1
for file in LICENSE LGPL2_1.txt; do
    sed 's/[[:blank:]]*$//' "$temp/goo/$file" > "$out/licenses/goofit/$file"
done
emcmake cmake -S "$temp/goo" -B "$temp/build" -G Ninja -DCMAKE_BUILD_TYPE=MinSizeRel \
    -DCMAKE_CXX_FLAGS_MINSIZEREL="-Oz -flto -DNDEBUG"
cmake --build "$temp/build" --target Minuit2 --parallel 6
em++ -std=c++17 -Oz -flto -DNDEBUG -I"$temp/goo/inc" fit.cpp \
    -L"$temp/build/lib" -lMinuit2 -lMinuit2Math --no-entry \
    -sEXPORTED_FUNCTIONS=_runFit,_convert,_bounded -sSTANDALONE_WASM -sFILESYSTEM=0 \
    -o "$out/goofit-core.wasm"
chmod 644 "$out/goofit-core.wasm"
