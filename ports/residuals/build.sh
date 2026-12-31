#!/usr/bin/env bash
set -euo pipefail

here=$(cd -- "$(dirname -- "$0")" && pwd)
out=${1:-${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/residuals-1231}
rust_repo=${MINUIT2_RS_REPO:-$HOME/code/oss/minuit2-rs}
root_repo=${ROOT_REPO:-$HOME/code/oss/root}
rust_pin=a9a64ab3376a0824dce159162dd6049f1d74530f
root_pin=5a24534344ecfc010308504c07caa97495aa58d6

mkdir -p "$out"
out=$(cd -- "$out" && pwd)
export TMPDIR="$out/tmp"
mkdir -p "$TMPDIR"

snapshot() {
    local repo=$1 pin=$2 dest=$3
    shift 3
    if [[ ! -f $dest/.revision ]]; then
        mkdir -p "$dest"
        if [[ -f $repo ]]; then
            [[ $(git get-tar-commit-id < "$repo") == "$pin" ]]
            tar -xf "$repo" -C "$dest"
        else
            git -C "$repo" archive "$pin" "$@" | tar -xf - -C "$dest"
        fi
        echo "$pin" > "$dest/.revision"
    fi
    test "$(cat "$dest/.revision")" = "$pin"
}

snapshot "$rust_repo" "$rust_pin" "$out/rust-src"
snapshot "$root_repo" "$root_pin" "$out/root-src" LGPL2_1.txt LICENSE core/foundation math/mathcore math/minuit2
mkdir -p "$out/rust"
cp "$here/Cargo.toml" "$here/Cargo.lock" "$here/rust.rs" "$out/rust/"
CARGO_HOME="${CARGO_HOME:-$out/cargo}" CARGO_TARGET_DIR="$out/rust-target" \
    cargo build --manifest-path "$out/rust/Cargo.toml" --release --locked --jobs 3

cmake -S "$out/root-src/math/minuit2" -B "$out/root-build" -DCMAKE_BUILD_TYPE=Release -DCMAKE_POSITION_INDEPENDENT_CODE=ON
cmake --build "$out/root-build" --config Release --target Minuit2 --parallel 3
cmake -S "$here" -B "$out/root-bridge" -DCMAKE_BUILD_TYPE=Release -DMinuit2_DIR="$out/root-build"
cmake --build "$out/root-bridge" --config Release --parallel 3
