#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tasks="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks"
mkdir -p "$tasks"
work=$(mktemp -d "$tasks/profiles.XXXXXXXX")
trap 'rm -r "$work"' EXIT

run_cpp() {
    local revision=035820a70b41c3e29dafa1ea564b884b56ef0599
    curl -fsSL --retry 3 "https://codeload.github.com/GooFit/Minuit2/tar.gz/$revision" -o "$work/src.tar.gz"
    echo "fe1ca937729b7cb02508ea0850f85999b5e33188bc49772e5f9232bbfc125c97  $work/src.tar.gz" | shasum -a 256 -c -
    mkdir "$work/src"
    tar xf "$work/src.tar.gz" -C "$work/src" --strip-components=1
    cmake -S "$work/src" -B "$work/build" -DCMAKE_BUILD_TYPE=Release -DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF
    cmake --build "$work/build" --target Minuit2 --parallel 3
    "${CXX:-c++}" -std=c++17 -O2 -I"$work/src/inc" contour.cpp \
        -L"$work/build/lib" -lMinuit2 -lMinuit2Math -o "$work/contour"
    echo 'GooFit Minuit2 v6-42-00'
    "$work/contour" > "$work/goofit.txt"
}

run_root() {
    local revision=13fa4754e611b6dafe036acd253b5e841ea5b4d2
    git -C "${ROOT_REPO:-$HOME/code/oss/root}" archive "$revision" math/minuit2 math/mathcore/{inc,src} \
        core/foundation/inc LICENSE LGPL2_1.txt | tar xf - -C "$work"
    cmake -S "$work/math/minuit2" -B "$work/build" -DBUILD_TESTING=OFF -DCMAKE_BUILD_TYPE=Release
    cmake --build "$work/build" --parallel 3 --target Minuit2
    "${CXX:-c++}" -std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
        -I"$work/math/minuit2/inc" -I"$work/math/mathcore/inc" -I"$work/core/foundation/inc" \
        contour.cpp "$work/build/lib/libMinuit2.a" "$work/build/lib/libMinuit2Math.a" -o "$work/contour"
    echo "ROOT Minuit2 $revision"
    "$work/contour" > "$work/root.txt"
}

run_rust() {
    local revision=$1
    local project="$work/$revision"
    mkdir -p "$project/src"
    cp contour.rs "$project/src/main.rs"
    cat > "$project/Cargo.toml" <<TOML
[package]
name = "contour-check"
version = "0.1.0"
edition = "2024"

[dependencies]
minuit2 = { git = "https://github.com/machine-made/minuit2-rs", rev = "$revision" }
TOML
    echo "minuit2-rs $revision"
    CARGO_TARGET_DIR="$work/target" cargo run --quiet --manifest-path "$project/Cargo.toml" > "$work/$2.txt"
}

case "${1:-all}" in
    root) run_root; exit ;;
    cpp|rust|all|points) ;;
    *) echo "usage: $0 [cpp|root|rust|all|points]" >&2; exit 2 ;;
esac
if [[ ${1:-all} != rust ]]; then
    run_cpp
fi
if [[ ${1:-all} != cpp ]]; then
    run_rust bf6f3680fa36c62ff5e6a6198c731d9e69324828 rust
    run_rust 815880c43a2d68537b2bad3bd9d9b34cdf08c455 pr64
fi
if [[ ${1:-all} == points ]]; then
    python3 - "$work" <<'PY'
import json
import sys
from pathlib import Path

points = {}
for key in ("goofit", "rust", "pr64"):
    contours = {"8": [], "64": []}
    for line in (Path(sys.argv[1]) / f"{key}.txt").read_text().splitlines():
        count, x, y = line.split()
        contours[count].append([float(x), float(y)])
    for count, vertices in contours.items():
        assert len(vertices) == int(count)
    points[key] = contours

out = Path("../../docs/issues/points.json")
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(points, separators=(",", ":"), allow_nan=False) + "\n")
PY
fi
