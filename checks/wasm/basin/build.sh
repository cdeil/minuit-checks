#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export CARGO_TARGET_DIR="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/wasm-basin/target"

# Keep local paths out of panic messages embedded in the binary.
export CARGO_ENCODED_RUSTFLAGS="--remap-path-prefix=${CARGO_HOME:-$HOME/.cargo}=/cargo"
CARGO_ENCODED_RUSTFLAGS+=$'\x1f'"--remap-path-prefix=$(rustc --print sysroot)=/rust"
CARGO_ENCODED_RUSTFLAGS+=$'\x1f'"--remap-path-prefix=$PWD=/minuit-checks"

test "$(wasm-bindgen --version)" = "wasm-bindgen 0.2.130" || {
    echo 'Install wasm-bindgen-cli 0.2.130 (see README.md)' >&2
    exit 1
}
cargo build --release --locked --target wasm32-unknown-unknown --lib
wasm-bindgen --target web --no-typescript --omit-default-module-path \
    --remove-name-section --remove-producers-section \
    --out-dir "$CARGO_TARGET_DIR/pkg" --out-name basin \
    "$CARGO_TARGET_DIR/wasm32-unknown-unknown/release/basin_checks.wasm"
install -m 644 "$CARGO_TARGET_DIR/pkg/basin_bg.wasm" ../../../docs/wasm/basin.wasm
cat interface.js "$CARGO_TARGET_DIR/pkg/basin.js" > ../../../docs/wasm/basin.js
cargo run --release --locked --example native | node verify.mjs
