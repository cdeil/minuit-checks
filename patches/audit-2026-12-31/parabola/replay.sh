#!/usr/bin/env bash
set -euo pipefail

data=${MINUIT_CHECKS_DATA:-"$HOME/data/minuit-checks"}
builds=${1:-"$data/tasks/night-1231"}
scratch=${2:-"$data/tasks/parabola-1231/replay"}
source_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
mkdir -p "$scratch"
[[ -f "$builds/bin/base/lib/libMinuit2.a" ]] || {
    echo 'Build the standalone baseline and pass its directory to replay.sh' >&2
    exit 2
}

flags=(-std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes
    -I"$builds/bin/base/inc" -I"$builds/base/math/mathcore/inc" -I"$builds/base/core/foundation/inc")
libs=("$builds/bin/base/lib/libMinuit2.a" "$builds/bin/base/lib/libMinuit2Math.a" -pthread)
c++ "${flags[@]}" -c "$source_dir/probe.cxx" -o "$scratch/probe.o"
c++ "${flags[@]}" -c "$source_dir/../independent/contours.cxx" -o "$scratch/contours.o"

for variant in base divided stable linear hit bracket; do
    variant_libraries=("${libs[@]}")
    if [[ $variant != base ]]; then
        case "$variant" in
            divided) unit=MnParabolaFactory; patch=divided-differences ;;
            stable) unit=MnFunctionCross; patch=stable-crossing-root ;;
            linear) unit=MnFunctionCross; patch=linear-crossing ;;
            bracket) unit=MnFunctionCross; patch=bracket-limit-hit ;;
            hit) unit=MnFunctionCross; patch=linear-profile-hit ;;
        esac
        path="math/minuit2/src/$unit.cxx"
        work="$scratch/$variant"
        mkdir -p "$work/$(dirname "$path")"
        cp "$builds/base/$path" "$work/$path"
        (cd "$work" && git apply --whitespace=error --include="$path" "$source_dir/$patch.patch")
        c++ "${flags[@]}" -c "$work/$path" -o "$work/$unit.o"
        variant_libraries=("$work/$unit.o" "${libs[@]}")
    fi
    if [[ $variant == base || $variant == linear || $variant == hit || $variant == bracket ]]; then
        c++ "${flags[@]}" "$source_dir/scale-grid.cxx" "${variant_libraries[@]}" -o "$scratch/scale-$variant"
    fi
    c++ "$scratch/probe.o" "${variant_libraries[@]}" -o "$scratch/probe-$variant"
    c++ "$scratch/contours.o" "${variant_libraries[@]}" -o "$scratch/contours-$variant"
done
python3 "$source_dir/compare.py" "$scratch"
python3 "$source_dir/scale.py" "$scratch"/scale-{base,linear,hit,bracket}
