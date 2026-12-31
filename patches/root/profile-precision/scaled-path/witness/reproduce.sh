#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
build_dir=${MINUIT_SCALED_PATH:?}
export BASIN_REFERENCE="$build_dir/scores"
py=${PYTHON:-python3}
unset BASIN_IDS BASIN_TRACE BASIN_SIDE_COUNTS BASIN_WARP BASIN_REMOTE BASIN_ACTION BASIN_SEED_SCALE BASIN_SOFTEN_THRESHOLD BASIN_PROBES
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
out=$(mktemp -d "$PWD/replay.XXXXXX")
trap 'rm -rf "$out"' EXIT
export BASIN_TRACE_DIRECTORY="$out"

bash build.sh
"$py" -B trace.py select > "$out/ids.txt"
for name in float double double-flatstart double-closer double-bigger; do
    case "$name" in
        float) single=1; sc=1 ;;
        double) single=0; sc=1 ;;
        double-flatstart) single=0; sc=0 ;;
        double-closer) single=0; sc=.5 ;;
        double-bigger) single=0; sc=1.5 ;;
    esac
    MINUIT_CONTINUATION_MODE=base BASIN_IDS="$out/ids.txt" BASIN_TRACE=1 BASIN_SEED_SCALE="$sc" \
        ./oblique "$single" 30000 949 > /dev/null 2> "$out/$name.trace"
done
"$py" -B trace.py

for design in baseline W R C E G WG WRE W-repair WG-repair WRE-repair P; do
    probes="${design%-repair}"
    action="${design##*-}"
    [[ "$design" != baseline ]] || probes=
    MINUIT_CONTINUATION_MODE=scaled-stop BASIN_PROBES="$probes" BASIN_ACTION="$action" \
        ./oblique 1 30000 949 > "$out/oblique-$design.tsv"
    "$py" -B score.py oblique "$out/oblique-$design.tsv"
    rm "$out/oblique-$design.tsv"
    MINUIT_CONTINUATION_MODE=scaled-stop BASIN_IDS="$out/ids.txt" BASIN_SIDE_COUNTS=1 \
        BASIN_PROBES="$probes" BASIN_ACTION="$action" \
        ./oblique 1 30000 949 > /dev/null 2> "$out/cost-$design.trace"
done
"$py" -B target_cost.py baseline W W-repair WG WG-repair WRE-repair

for design in W WG; do
    MINUIT_CONTINUATION_MODE=scaled-stop BASIN_PROBES="$design" BASIN_ACTION=repair \
        "$py" -B likeness.py --count "${BASIN_LIKELIHOOD_COUNT:-2000}" --kinds gauss poisson > "$out/likelihood-$design.jsonl"
    "$py" -B score.py likelihood "$out/likelihood-$design.jsonl"
done

bash holdout.sh
