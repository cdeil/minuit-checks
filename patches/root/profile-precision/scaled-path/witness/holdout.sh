#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

py=${PYTHON:-python3}
holdout_dir=$(mktemp -d "$PWD/holdout.XXXXXX")
trap 'rm -rf "$holdout_dir"' EXIT
for family in heldout stretched compressed remote; do
    [[ $# -eq 0 || "$1" == "$family" ]] || continue
    unset BASIN_WARP BASIN_REMOTE
    n=12000
    case "$family" in
        stretched) export BASIN_WARP=.25 ;;
        compressed) export BASIN_WARP=2.5 ;;
        remote) n=960; export BASIN_REMOTE=1 ;;
    esac
    echo "Family $family"
    out="$holdout_dir/$family"
    mkdir -p "$out"
    MINUIT_CONTINUATION_MODE=base ./oblique 1 "$n" 193 > "$out/oblique-base.tsv"
    MINUIT_CONTINUATION_MODE=base ./oblique 0 "$n" 193 > "$out/oblique-double.tsv"
    MINUIT_CONTINUATION_MODE=scaled-stop ./oblique 1 "$n" 193 > "$out/oblique-scaled-stop.tsv"
    for design in W WG WRE; do
        MINUIT_CONTINUATION_MODE=scaled-stop BASIN_PROBES="$design" BASIN_ACTION=repair ./oblique 1 "$n" 193 > "$out/oblique-$design.tsv"
    done
    BASIN_UNBOUNDED=1 BASIN_SCORE_SOURCE="$out" "$py" -B score.py oblique "$out"/oblique-{scaled-stop,W,WG,WRE}.tsv
done
