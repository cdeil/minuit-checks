#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export CARGO_TARGET_DIR="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/wasm-rust/target"

# Keep local paths out of panic messages embedded in the binary.
export CARGO_ENCODED_RUSTFLAGS="--remap-path-prefix=${CARGO_HOME:-$HOME/.cargo}=/cargo"
CARGO_ENCODED_RUSTFLAGS+=$'\x1f'"--remap-path-prefix=$(rustc --print sysroot)=/rust"
CARGO_ENCODED_RUSTFLAGS+=$'\x1f'"--remap-path-prefix=$PWD=/minuit-checks"

cargo build --release --locked --target wasm32-unknown-unknown --lib
install -m 644 "$CARGO_TARGET_DIR/wasm32-unknown-unknown/release/minuit_checks.wasm" ../../../docs/wasm/rust.wasm
cargo run --release --locked --example native | node verify.mjs
