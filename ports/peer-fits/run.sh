#!/usr/bin/env bash
# Requires checked-out pins from survey.md, a ROOT build, and the runtimes below.
set -euo pipefail
oss=$(cd "${1:?port checkouts directory required}" && pwd)
root_build=$(cd "${2:?standalone master build required}" && pwd)
work=${3:?new scratch directory required}
: "${NATIVE_PROJECT:?Julia environment with NativeMinuit v0.8.1 required}"
: "${JAVA_HOME:?JDK directory required}"
python=${PYTHON:-python3}
here=$(cd "$(dirname "$0")" && pwd)
fixture="$here/cases.tsv"
mkdir "$work"
work=$(cd "$work" && pwd)
if [[ -f $root_build/src/math/minuit2/src/MnMatrix.cxx ]]; then
    sources=$root_build/src
    libs=$root_build/build/lib
else
    sources=$root_build/root
    libs=$root_build/root-build/lib
fi
c++ -std=c++17 -O3 -ffp-contract=off -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
    -I"$sources/math/minuit2/inc" -I"$sources/math/mathcore/inc" -I"$sources/core/foundation/inc" \
    "$here/peer.cxx" "$libs/libMinuit2.a" "$libs/libMinuit2Math.a" -o "$work/root-probe"
"$work/root-probe" "$fixture" > "$work/root.tsv"

export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$oss/pyminuit-rob/src${PYTHONPATH:+:$PYTHONPATH}"
for engine in cpp-python pure-python-2 pure-python-1; do
    "$python" "$here/peer.py" "$fixture" "$engine" > "$work/$engine.tsv"
done
JULIA_NUM_THREADS=1 julia --startup-file=no --project="$NATIVE_PROJECT" "$here/peer.jl" "$fixture" > "$work/julia.tsv"

mkdir "$work/go"
cp "$here/peer.go" "$work/go/"
(
    cd "$work/go"
    go mod init example.local/minuit-checks
    go mod edit -require=github.com/empack/minuit2go@v0.0.0 \
        -replace="github.com/empack/minuit2go=$oss/minuit2go"
    GOCACHE="$work/go-cache" GOMAXPROCS=2 go run . "$fixture" > "$work/go.tsv"
)

mkdir -p "$work/rust/src" "$work/rust-source"
git -C "$oss/minuit2-rs" archive a9a64ab3376a0824dce159162dd6049f1d74530f | tar -xf - -C "$work/rust-source"
cp "$here/peer.rs" "$work/rust/src/main.rs"
cat > "$work/rust/Cargo.toml" <<RUST
[package]
name = "minuit-checks-peer"
version = "0.1.0"
edition = "2024"
[dependencies]
minuit2 = { path = "$work/rust-source" }
RUST
CARGO_TARGET_DIR="$work/rust-target" CARGO_BUILD_JOBS=2 \
    cargo run --release --quiet --manifest-path "$work/rust/Cargo.toml" -- "$fixture" > "$work/rust.tsv"

jar="$work/commons-math3-3.6.1.jar"
curl -fLsS https://repo.maven.apache.org/maven2/org/apache/commons/commons-math3/3.6.1/commons-math3-3.6.1.jar -o "$jar"
mkdir "$work/hps" "$work/jas"
"$JAVA_HOME/bin/javac" -cp "$jar" -d "$work/hps" \
    "$oss/hps-java/tracking/src/main/java/org/hps/minuit/"*.java "$here/Peer.java"
"$JAVA_HOME/bin/java" -cp "$work/hps:$jar" Peer "$fixture" hps > "$work/hps.tsv"
sed 's/org\.hps\.minuit/org.freehep.math.minuit/g' "$here/Peer.java" > "$work/jas/Peer.java"
find "$oss/jas4pp/freehep/math/freehep-jminuit/src/main" -name '*.java' -print0 | \
    xargs -0 "$JAVA_HOME/bin/javac" -d "$work/jas" "$work/jas/Peer.java"
"$JAVA_HOME/bin/java" -cp "$work/jas" Peer "$fixture" jas > "$work/jas.tsv"
"$python" "$here/summarize.py" "$work"/*.tsv > "$work/summary.csv"
