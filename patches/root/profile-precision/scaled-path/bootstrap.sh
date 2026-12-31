#!/usr/bin/env bash
# Build the pinned standalone ROOT archive from local Git objects.
set -euo pipefail
cd "$(dirname "$0")"
root=${ROOT_REPO:-"$HOME/code/oss/root"}
dest=${1:-"$PWD/standalone"}
ref=5a24534344ecfc010308504c07caa97495aa58d6
git -C "$root" cat-file -e "$ref^{commit}"
mkdir -p "$dest"
dest=$(cd "$dest" && pwd)
if [[ ! -f $dest/base/.root-source ]]; then
    mkdir -p "$dest/base"
    git -C "$root" archive "$ref" math/minuit2 math/mathcore/inc math/mathcore/src \
        core/foundation/inc LICENSE LGPL2_1.txt | tar -xf - -C "$dest/base"
    printf '%s\n' "$ref" > "$dest/base/.root-source"
fi
[[ $(cat "$dest/base/.root-source") == "$ref" ]]
cmake -S "$dest/base/math/minuit2" -B "$dest/build" \
    -DCMAKE_BUILD_TYPE=Release -DCMAKE_POSITION_INDEPENDENT_CODE=ON \
    -DBUILD_TESTING=OFF -Dminuit2_standalone=ON
cmake --build "$dest/build" --parallel "${JOBS:-4}"
mkdir -p "$dest/bin/base/lib" "$dest/bin/base/inc"
cp "$dest/build/lib/libMinuit2.a" "$dest/build/lib/libMinuit2Math.a" "$dest/bin/base/lib/"
cp -R "$dest/base/math/minuit2/inc/." "$dest/bin/base/inc/"
printf 'MINUIT_BASE=%s\n' "$dest"
