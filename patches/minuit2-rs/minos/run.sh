#!/usr/bin/env bash
# Run in a temporary source tree without touching an existing branch.
set -euo pipefail
rs=${1:?Usage: run.sh /path/to/minuit2-rs [--pr59] [path/to/base.rows]}
revision=bf6f3680fa36c62ff5e6a6198c731d9e69324828
patch=bounded.patch
if [[ ${2:-} == --pr59 ]]; then
    revision=fc394c618d2e201dad4547264b4224572d74e340
    patch=bracket.patch
    shift
fi
rows=${2:-}
if [[ -n $rows ]]; then rows="$(cd "$(dirname "$rows")" && pwd)/$(basename "$rows")"; fi
here=$(cd "$(dirname "$0")" && pwd)
tasks="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks"
mkdir -p "$tasks"
work=$(mktemp -d "$tasks/rs-minos.XXXXXXXX")
trap 'rm -r "$work"' EXIT
echo "$revision + $patch"
git -C "$rs" archive "$revision" | tar -xf - -C "$work"
cd "$work"
export CARGO_TARGET_DIR="$work/target"
cp "$here/profile.rs" src/bin/
if [[ -n $rows ]]; then cp "$here/photons.rs" src/bin/; fi
echo 'profiles engine domain cases valid correct outside calls'
for engine in before after; do
    if [[ $engine == after ]]; then git apply --whitespace=error-all "$here/$patch"; fi
    cargo run --locked --quiet --bin profile > "$engine.profile"
    awk -v engine="$engine" '
      NR>1 {
        k=($6==-$2 || $7==$3 ? "clipped" : "interior")
        n[k]++
        passed[k]+=$14
        valid[k]+=$13
        outside[k]+=($12>0)
        calls[k]+=$10
        if ($10!=$11) exit 2
        if (engine=="after" && (!$14 || $12 || ($15!=($6==-$2)) || ($16!=($7==$3)))) exit 2
      }
      END {
        if (n["clipped"]!=912 || n["interior"]!=384) exit 2
        for(k in n) print "profiles", engine,k,n[k],valid[k],passed[k],outside[k],calls[k]
      }' "$engine.profile"
    if [[ -n $rows ]]; then
        cargo run --locked --quiet --bin photons < "$rows" > "$engine.counts"
    fi
done
if [[ -n $rows ]]; then
    echo 'scale fits minima before after gained lost wrong_after outside_before outside_after'
    awk '
      FNR==1 { next }
      NR==FNR { id[FNR]=$1; status[FNR]=$8; pass[FNR]=$10; prev[FNR]=$11; next }
      {
        if (id[FNR]!=$1 || status[FNR]!=$8) exit 2
        n[$2]++
        ok[$2]+=$8
        b[$2]+=pass[FNR]
        a[$2]+=$10
        gain[$2]+=(!pass[FNR] && $10)
        lost[$2]+=(pass[FNR] && !$10)
        wrong[$2]+=($9 && !$10)
        old[$2]+=(prev[FNR]>0)
        out[$2]+=($11>0)
      }
      END {
        split("raw power step", modes)
        for(i=1;i<=3;i++){
           k=modes[i]
           if (n[k]!=810) exit 2
           print k,n[k],ok[k],b[k],a[k],gain[k],lost[k],wrong[k],old[k],out[k]
        }
      }' before.counts after.counts
fi
cargo test --locked --test minos --test contours
if [[ $patch == bracket.patch ]]; then cargo test --locked --test bounded_minos; fi
