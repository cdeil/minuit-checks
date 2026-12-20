# Exact Rust workload snapshots

Review proposal for [minuit2-rs #67](https://github.com/machine-made/minuit2-rs/issues/67), based on [v0.7.1 at bf6f368](https://github.com/machine-made/minuit2-rs/commit/bf6f3680fa36c62ff5e6a6198c731d9e69324828). [Reproduce the original 0/15 result](../../../checks/parity/README.md#why-can-zero-match-while-all-15-pass).

[The patch](baseline.patch) separates exact Rust snapshots from the stored ROOT comparison reports. Those reports feed the existing parity tests. The new fixture preserves all fields, including scan points, contours and MINOS call counts, at the runner’s current precision. Missing and extra fields now appear by name. No optimizer code or tolerances change.

## Apply and test

Run from the root of minuit-checks with Git, Python 3.12+ and Rust 1.100.1. Set `rs` to an existing minuit2-rs checkout containing the pinned commit. The commands apply the patch to a temporary source archive and leave both checkouts untouched.

```sh
(
  set -eu
  rs="$HOME/code/oss/minuit2-rs"
  patch="$PWD/patches/minuit2-rs/baseline/baseline.patch"
  tasks="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks"
  mkdir -p "$tasks"
  tmp=$(mktemp -d "$tasks/rs-baseline.XXXXXXXX")
  trap 'rm -r "$tmp"' EXIT
  git -C "$rs" archive bf6f3680fa36c62ff5e6a6198c731d9e69324828 | tar -xf - -C "$tmp"
  cd "$tmp"
  git apply --check "$patch"
  git apply "$patch"
  python3 -I scripts/test_rust_baseline.py
  python3 -I scripts/test_parity_ulp.py
  python3 -I scripts/check_rust_baseline.py
)
```

## Verification and limits

Both `x86_64-unknown-linux-gnu` and `aarch64-apple-darwin` passed 15/15 exact workloads, four new unit tests and 34 existing parity tests with Rust 1.100.1. In a separate macOS check, removing a contour field, incrementing a MINOS count and moving a scan coordinate by one ULP produced exactly three named failures and exit code 1.

Thirteen workloads agree exactly between these hosts. Only `quadratic2_limited_migrad` and `quadratic2_scan_p1_limited` need separate snapshots. The proposed checker selects the Rust host target explicitly. Other targets exit 2 with a diagnostic. Compiler or math library changes can still affect the last bits on the same target. Adding another target requires reviewing its release-mode outputs.
