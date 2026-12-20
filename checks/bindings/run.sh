#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tasks="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks"
mkdir -p "$tasks"
work=$(mktemp -d "$tasks/bindings.XXXXXXXX")
trap 'rm -r "$work"' EXIT
uv venv --python 3.13 "$work/venv"
export VIRTUAL_ENV="$work/venv"
export PATH="$VIRTUAL_ENV/bin:$PATH"
uv pip install maturin==1.16.0 numpy==2.5.5 iminuit==2.33.0

check() {
    local label=$1 revision=$2 sha=$3 src="$work/$1"
    shift 3
    echo "$label $revision"
    curl -fsSL --retry 3 "https://codeload.github.com/machine-made/minuit2-rs/tar.gz/$revision" -o "$work/source.tar.gz"
    echo "$sha  $work/source.tar.gz" | shasum -a 256 -c -
    mkdir "$src"
    tar xf "$work/source.tar.gz" -C "$src" --strip-components=1
    # These three different source trees all have package version 0.7.1.
    (cd "$src" && CARGO_TARGET_DIR="$src/target" maturin build --quiet --locked --release --out wheels)
    uv pip install --reinstall --no-deps "$src"/wheels/*.whl
    python check.py "$@"
}

check v0.7.1 bf6f3680fa36c62ff5e6a6198c731d9e69324828 \
    01261ffe16598ac303af1fc05c7bb8beef83e73ef5fcf5a44eb7a93cc2b25ebb --expect-bug
check pr68 e553f5a2b27d9233bb3e1f8fbb2e510b88477774 \
    8faae525c8e53d30d45f1122ee435cf8fe0cfc7d76a7a64bcd06b4ca163245ac --expect-bug
check pr59 fc394c618d2e201dad4547264b4224572d74e340 \
    9f53baee6f10f1d9f048ff70d99b90a78c5969b009d1d5b238cda32b58d746d5

# Unlike two separately installed wheels, an extension that embeds minuit2
# needs one Cargo dependency graph for both Python bindings.
consumer() {
    local package="$work/$1/consumer"
    mkdir -p "$package/src"
    echo 'fn main() {}' > "$package/src/main.rs"
    cat > "$package/Cargo.toml" <<'TOML'
[workspace]
[package]
name = "consumer"
version = "0.1.0"
edition = "2024"

[dependencies]
pyo3 = "=0.30.1"
minuit2 = { path = "..", features = ["python"] }
TOML
    cargo generate-lockfile --manifest-path "$package/Cargo.toml"
}

if consumer v0.7.1 2>"$work/error"; then
    echo "Expected a PyO3 links conflict on v0.7.1" >&2
    exit 1
fi
grep 'links to the native library .*pyo3-python' "$work/error" || { cat "$work/error" >&2; exit 1; }
consumer pr68
echo "PyO3 0.30.1 resolves with PR #68"
