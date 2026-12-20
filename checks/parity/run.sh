#!/usr/bin/env bash
set -euo pipefail
from=$PWD
cd "$(dirname "$0")"
tasks="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks"
mkdir -p "$tasks"
work=$(mktemp -d "$tasks/parity.XXXXXXXX")
trap 'rm -r "$work"' EXIT

fetch() {
    local repo=$1 revision=$2 sha=$3 dest=$4
    curl -fsSL --retry 3 "https://codeload.github.com/$repo/tar.gz/$revision" -o "$work/source.tar.gz"
    echo "$sha  $work/source.tar.gz" | shasum -a 256 -c -
    mkdir "$dest"
    tar xf "$work/source.tar.gz" -C "$dest" --strip-components=1
}

fetch machine-made/minuit2-rs bf6f3680fa36c62ff5e6a6198c731d9e69324828 \
    01261ffe16598ac303af1fc05c7bb8beef83e73ef5fcf5a44eb7a93cc2b25ebb "$work/rs"
for patch in "$@"; do
    [[ $patch == /* ]] || patch="$from/$patch"
    (cd "$work/rs" && git apply --whitespace=error-all "$patch")
done
cp curvature.rs "$work/rs/src/bin/curvature.rs"
(
    cd "$work/rs"
    CARGO_TARGET_DIR=target cargo build --quiet --locked --release --bin curvature --bin ref_compare_runner
    target/release/curvature
)

compare() {
    local tag=$1 revision=$2 sha=$3 expected=$4
    local source="$work/$tag" build="$work/$tag/build"
    echo "GooFit/Minuit2 $tag"
    fetch GooFit/Minuit2 "$revision" "$sha" "$source"
    cmake -S "$source" -B "$build" -DCMAKE_BUILD_TYPE=Release -DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF
    cmake --build "$build" --target Minuit2 --parallel 3
    local flags=(-std=c++17 -O3 -DNDEBUG -I"$source/inc" -L"$build/lib")
    "${CXX:-c++}" "${flags[@]}" curvature.cpp -lMinuit2 -lMinuit2Math -o "$build/curvature"
    "$build/curvature" "$expected"
    "${CXX:-c++}" "${flags[@]}" "$work/rs/tools/ref_runner_cpp/main.cpp" \
        -lMinuit2 -lMinuit2Math -o "$build/runner"
    (
        cd "$work/rs"
        python3 scripts/compare_ref_vs_rust.py --ref-bin "$build/runner" \
            --rust-cmd "target/release/ref_compare_runner --workload" --report-dir "$PWD/reports/$tag"
        python3 - "reports/$tag/diff_results.csv" <<'PY'
import csv
import sys
with open(sys.argv[1]) as f:
    rows = list(csv.DictReader(f))
bad = [r for r in rows if r["status"] != "pass"]
if len(rows) != 15 or bad:
    raise SystemExit(f"{len(rows)} workloads, unexpected results {bad}")
PY
    )
}

compare 6.40.02 c0c6a26a6510f52b887af7965762b31302930e2c \
    633fa5b3c2fa36d75165e519934bd96e79a4ba55462ace5958bf6113a8562322 1.5
compare 6.42.00 035820a70b41c3e29dafa1ea564b884b56ef0599 \
    fe1ca937729b7cb02508ea0850f85999b5e33188bc49772e5f9232bbfc125c97 4
