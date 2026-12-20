# minuit2-rs in the browser

The page runs [minuit2-rs 0.7.1](https://github.com/machine-made/minuit2-rs/tree/bf6f3680fa36c62ff5e6a6198c731d9e69324828)
with its default numerical settings, two free parameters and error definition 1.
The [wrapper](src/lib.rs) records every objective evaluation. HESSE and MINOS
start from a new MIGRAD minimum and omit the preliminary calls from their
traces. MINOS reports signed errors for x and y. The separate `roundTrip`
function calls the crate's two-sided sine transformation in both directions.

## Build and verify

From the repository root with Rust 1.100.1 and Node 24 or newer, run

```sh
rustup target add wasm32-unknown-unknown
checks/wasm/rust/build.sh
```

This updates [rust.wasm](../../../docs/wasm/rust.wasm) and compares the
[JavaScript interface](../../../docs/wasm/rust.js) against a native build.
It checks two starts with different step sizes, every recorded call, the
fitted values, errors, covariance, profile intervals and three limit examples.
The exact fit checks use the same Rust toolchain for both targets. Rounding
differences can change the evaluation path on other platforms.

Cargo stores build products under `$MINUIT_CHECKS_DATA/tasks/wasm-rust`,
defaulting to `~/data/minuit-checks/tasks/wasm-rust`. To rebuild with a
modified library, replace the `minuit2` dependency in [Cargo.toml](Cargo.toml)
with `minuit2 = { path = "/path/to/minuit2-rs", default-features = false }`,
run `cargo update -p minuit2 --manifest-path checks/wasm/rust/Cargo.toml`,
then repeat the build. The wrapper and module are available under the
[GNU LGPL 2.1 or later](../../../docs/wasm/licenses/rust/LGPL-2.1.txt).
See the [source and licence notices](../../../docs/wasm/licenses/rust/NOTICE.txt).
