#!/usr/bin/env bash
# Native builds using public archives. The optional third argument keeps the raw tables.
set -euo pipefail
root=${1:?Usage: run.sh ROOT minuit2-rs [output-directory] or run.sh -}
rs=${2:-}
out=${3:-}
here=$(cd "$(dirname "$0")" && pwd)
tasks="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks"
mkdir -p "$tasks"
work=$(mktemp -d "$tasks/seed.XXXXXXXX")
trap 'rm -r "$work"' EXIT
if [[ -n $out && $out != --pack ]]; then
    mkdir -p "$out"
    out=$(cd "$out" && pwd)
fi
if [[ $root == - ]]; then
    tar -xf - -C "$work"
else
    base=13fa4754e611b6dafe036acd253b5e841ea5b4d2
    pr=69784e8243adead44187addc5d2a9c233203d022
    git -C "$root" archive "$base" math/minuit2 math/mathcore/{inc,src} core/foundation/inc LICENSE LGPL2_1.txt |
        tar -xf - -C "$work"
    git -C "$root" diff "$base" "$pr" -- math/minuit2 > "$work/pr.diff"
    git -C "$rs" archive --prefix=rust/ bf6f3680fa36c62ff5e6a6198c731d9e69324828 | tar -xf - -C "$work"
    cp "$here/../../../docs/wasm/licenses/fortran/sources.zip" "$work/"
    if [[ $out == --pack ]]; then
        COPYFILE_DISABLE=1 tar -C "$work" -cf - .
        exit
    fi
fi
cd "$work"
python3 "$here/grid.py" > inputs.txt
unzip -q sources.zip
gfortran -std=legacy -w -O2 -I. "$here/gaussian.F" code/*.F -o f77
./f77 < inputs.txt > fortran.txt
cp "$here/gaussian.rs" rust/src/bin/
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$work/target}"
cargo run --manifest-path rust/Cargo.toml --release --no-default-features --locked --quiet --bin gaussian \
    < inputs.txt > rust.txt
cmake -S math/minuit2 -B build -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF >&2
run() {
    cmake --build build --parallel "${JOBS:-4}" --target Minuit2 >&2
    "${CXX:-c++}" -std=c++17 -O3 -DNDEBUG -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
        -Imath/minuit2/inc -Imath/mathcore/inc -Icore/foundation/inc \
        "$here/gaussian.cpp" build/lib/libMinuit2{,Math}.a -o fit
    ./fit < inputs.txt > "$1.txt"
}
apply() {
    git apply --exclude='math/minuit2/test/*' --whitespace=error-all "$@"
}
run parent
apply "$here/seed.patch"
run status
apply "$here/retry.patch"
run recovery
apply -R "$here/seed.patch" "$here/retry.patch"
git apply pr.diff
run draft
apply "$here/seed.patch" "$here/retry.patch"
run combined
python3 "$here/grid.py" {parent,status,recovery,draft,combined,fortran,rust}.txt
if [[ -n $out ]]; then cp inputs.txt {parent,status,recovery,draft,combined,fortran,rust}.txt "$out/"; fi
