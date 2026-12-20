#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
web=$here/../../../docs/wasm
licenses=$web/licenses/fortran
base=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/wasm-fortran
mkdir -p "$base"
tmp=$(mktemp -d "$base/build.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
tmp=$PWD

# Build the pinned translator on the host. Its runtime is in the source bundle.
curl -fsSL --retry 3 https://www.netlib.org/f2c/src.tgz -o src.tgz
echo 'b2824a6f7b75ffe0193ce9ba55463191a7af7c2ffe10e371e372451e2b527e09  src.tgz' | shasum -a 256 -c -
tar -xzf src.tgz
make -s -C src -f makefile.u -j4 CFLAGS="-O -std=gnu11 -w" f2c

if [[ ${1:-} == --refresh-sources ]]; then
    cern=https://raw.githubusercontent.com/apc-llc/cernlib/ef83476ab09eed4972aff95685fcb27c24e6a18c/2006/src/packlib/minuit
    mkdir code minuit
    read -ra routines < "$here/routines"
    for file in "${routines[@]}"; do
        curl -fsSL --retry 3 "$cern/code/$file.F" -o "code/$file.F"
    done
    for file in pilot.h d506dp.inc d506cm.inc; do
        curl -fsSL --retry 3 "$cern/minuit/$file" -o "minuit/$file"
    done
    curl -fsSL --retry 3 https://www.netlib.org/f2c/libf2c.zip -o libf2c.zip
    echo 'cc84253b47b5c036aa1d529332a6c218a39ff71c76974296262b03776f822695  libf2c.zip' | shasum -a 256 -c -
    unzip -q libf2c.zip s_cat.c s_copy.c s_cmp.c d_sign.c d_lg10.c pow_ri.c -d lib
    cp src/f2c.h lib/
    cp "$licenses"/{CERNLIB,GPL-2.0,f2c}.txt .
    # Fixed timestamps keep the corresponding source archive reproducible.
    touch -t 200601010000 code/* minuit/* lib/* ./*.txt
    zip -Xq sources.zip code/* minuit/* lib/* ./*.txt
    cp sources.zip "$licenses/"
else
    unzip -q "$licenses/sources.zip"
fi

# Preprocess files separately for the include guards. A single f2c unit
# supplies one definition of each shared Fortran COMMON block.
for file in "$here/driver.F" code/*.F; do
    gfortran -E -P -I. "$file"
done > all.f
src/f2c -A -w -r -R all.f
# Match libf2c's void returns exactly for WebAssembly's typed function calls.
sed -E 's/int (s_cat|s_copy)\(char/void \1(char/g' all.c > wasm.c
emcc -Wno-deprecated-non-prototype -std=c11 -O2 -DNO_OVERWRITE -Ilib \
    "$here/bridge.c" wasm.c lib/*.c --no-entry -sEXPORTED_FUNCTIONS=_run \
    -sINITIAL_HEAP=65536 -o fortran.wasm
gfortran -std=legacy -w "$here/native.F" all.f -o native
install -m 644 fortran.wasm "$web/fortran.wasm"
node "$here/check.mjs"
