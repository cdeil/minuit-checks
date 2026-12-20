#!/usr/bin/env bash
# Compare the conversion and the search independently at the pinned Rust revision.
set -euo pipefail
rs=${1:?Usage: run.sh /path/to/minuit2-rs [rows-directory]}
here=$(cd "$(dirname "$0")" && pwd)
tasks="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks"
mkdir -p "$tasks"
work=$(mktemp -d "$tasks/rust-limits.XXXXXXXX")
trap 'rm -r "$work"' EXIT
out=${2:-$work}
mkdir -p "$out"
out=$(cd "$out" && pwd)
if [[ $rs == - ]]; then
    tar xf - -C "$work"
else
    git -C "$rs" archive bf6f3680fa36c62ff5e6a6198c731d9e69324828 | tar xf - -C "$work"
fi
cd "$work"
git init -q
# Archived source files can predate binaries made for another variant.
# Keep the release and test artifacts private to this replay.
export CARGO_TARGET_DIR="$work/target"
cp "$here/fitgrid.rs" src/bin/
for v in original angle search covariance; do
    if [[ $v != original ]]; then git apply --whitespace=error-all "$here/$v.patch"; fi
    cargo run --locked --release --quiet --no-default-features --bin fitgrid > "$out/$v.rows"
done
cmp "$out/search.rows" "$out/covariance.rows"
# The first call at width 10^9 distinguishes conversion from search policy.
for v in original angle search; do
    awk -v mode="$v" '
        !$1 && $2==1 && $3==1e9 && $4==1 && $5==1.5 && $6==1 && $7==1.5 {
            first = (mode=="angle" ? 1.5 : 953.674)
            ok = ($12-first)^2 < 1e-6
        }
        END {if(!ok) exit 2}
    ' "$out/$v.rows"
done
echo "file passed gained lost accepted_miss calls"
awk '
    NF != 13 { exit 2 }
    {
        key = $1 FS $2 FS $3 FS $4 FS $5 FS $6 FS $7
        if (NR == FNR) {
            keys[FNR] = key
            old[FNR] = $8
        } else if (keys[FNR] != key) exit 2
        if (FNR == 1) pass = gained = lost = miss = calls = 0
        pass += $8
        gained += $8 && !old[FNR]
        lost += !$8 && old[FNR]
        miss += !$8 && $9
        calls += $13
        if (FNR == 1920) print FILENAME,pass,gained,lost,miss,calls
    }
    END { if (FNR != 1920 || NR != 4*1920) exit 2 }
' "$out"/{original,angle,search,covariance}.rows
rm src/bin/fitgrid.rs
cargo test --locked --no-default-features --lib
