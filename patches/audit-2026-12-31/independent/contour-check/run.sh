#!/usr/bin/env bash
set -euo pipefail

builds=$1
scratch=$2
shift 2
source_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
mkdir -p "$scratch"
builds=$(cd "$builds" && pwd)
scratch=$(cd "$scratch" && pwd)
f=math/minuit2/src/MnContours.cxx
mkdir -p "$scratch/src/$(dirname "$f")"
cp "$builds/base/$f" "$scratch/src/$f"
(cd "$scratch/src" && git apply --include="$f" "$source_dir/../contour-2d.patch")
grep -qF 'migrad.State() = second.UserState();' "$scratch/src/$f"
sed '/migrad.State() = second.UserState();/d' "$scratch/src/$f" > "$scratch/keep.cxx"
for variant in base contour-2d keep; do
    library=$variant
    sources=("$source_dir/warped-contours.cxx")
    if [[ $variant == keep ]]; then
        library=contour-2d
        sources+=("$scratch/keep.cxx")
    fi
    "${CXX:-c++}" -std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
        -I"$builds/bin/$library/inc" -I"$builds/base/math/mathcore/inc" -I"$builds/base/core/foundation/inc" \
        "${sources[@]}" "$builds/bin/$library/lib/libMinuit2"{,Math}.a \
        -pthread -o "$scratch/warped-$variant"
    "$scratch/warped-$variant" "$@" > "$scratch/warped-$variant.tsv" 2> "$scratch/warped-$variant.log"
done
