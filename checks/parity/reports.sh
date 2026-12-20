#!/usr/bin/env bash
# Replay the two reporting problems without installing ROOT.
set -euo pipefail
tasks="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks"
mkdir -p "$tasks"
work=$(mktemp -d "$tasks/reports.XXXXXXXX")
trap 'rm -r "$work"' EXIT
base=bf6f3680fa36c62ff5e6a6198c731d9e69324828
fix=96956e3efb088fdabf6925ba6ff3f4fed225d123
git init -q "$work/rs"
cd "$work/rs"
git fetch -q --depth=1 https://github.com/machine-made/minuit2-rs.git "$base" "$fix"
git checkout -q --detach "$base"
export CARGO_TARGET_DIR="$work/target"
cargo build --quiet --locked --release --bin ref_compare_runner

# The exact checker reads the snapshots from Git HEAD.
if python3 -I scripts/check_rust_baseline.py > "$work/log"; then
    echo "Expected the v0.7.1 snapshots to differ" >&2
    exit 1
fi
grep -Fx '0 of 15 equal' "$work/log"

# Supply upstream's stored C++ responses to the differential runner.
cat > "$work/reference" <<'SH'
#!/bin/sh
test "$1" = --workload || exit 1
cat "reports/verification/raw/ref/$2.json"
SH
chmod +x "$work/reference"
compare() {
    python3 -I scripts/compare_ref_vs_rust.py --ref-bin "$work/reference" \
        --rust-cmd "../target/release/ref_compare_runner --workload" --report-dir "$1"
}
if compare "$work/before" 2>"$work/error"; then
    echo "Expected v0.7.1 to reject the external directory" >&2
    exit 1
fi
grep -E 'ValueError: .*not in the subpath of|ValueError: .*not a subpath of' "$work/error"
git restore --source="$fix" -- scripts/compare_ref_vs_rust.py
compare "$work/after" > "$work/log"
grep -Fx 'Status counts: pass=15 warn=0 fail=0' "$work/log"
diff -r "$work/before" "$work/after"
echo 'Reports and raw results are identical.'
