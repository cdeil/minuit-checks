#!/usr/bin/env bash
# Rebuild the native reference and check the published module. Add --write to refresh the fixture.
set -euo pipefail
cd "$(dirname "$0")"
cache="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/goofit-test"
mkdir -p "$cache"
temp=$(mktemp -d "$cache/build.XXXXXXXX")
trap 'rm -r "$temp"' EXIT
revision=035820a70b41c3e29dafa1ea564b884b56ef0599
curl --retry 3 -fsSL "https://codeload.github.com/GooFit/Minuit2/tar.gz/$revision" -o "$temp/src.tar.gz"
echo "fe1ca937729b7cb02508ea0850f85999b5e33188bc49772e5f9232bbfc125c97  $temp/src.tar.gz" | shasum -a 256 -c -
mkdir "$temp/goo"
tar xf "$temp/src.tar.gz" -C "$temp/goo" --strip-components=1
cmake -S "$temp/goo" -B "$temp/build" -G Ninja -DCMAKE_BUILD_TYPE=MinSizeRel -DBUILD_SHARED_LIBS=OFF
cmake --build "$temp/build" --target Minuit2 --parallel 6
"${CXX:-c++}" -std=c++17 -Os -DNDEBUG -I"$temp/goo/inc" fit.cpp native.cpp \
    -L"$temp/build/lib" -lMinuit2 -lMinuit2Math -o "$temp/native"
node check.mjs "$temp/native" "$revision" "$@"
