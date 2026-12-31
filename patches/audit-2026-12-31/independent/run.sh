#!/usr/bin/env bash
set -euo pipefail

builds=${MINUIT_CHECKS_BUILDS:-"$HOME/data/minuit-checks/tasks/night-1231"}
scratch=${MINUIT_CHECKS_SCRATCH:-"$HOME/data/minuit-checks/tasks/root-critic"}
source_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
probe=$1
shift
mkdir -p "$scratch"
for variant in "$@"; do
    case "$variant" in
        hesse-edm-goal|hesse-goal|edm-goal-info) edm_goal=1 ;;
        *) edm_goal=0 ;;
    esac
    c++ -std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
        -I"$builds/bin/$variant/inc" -I"$builds/base/math/mathcore/inc" -I"$builds/base/core/foundation/inc" \
        "$source_dir/$probe.cxx" -DHAVE_EDM_GOAL="$edm_goal" "$builds/bin/$variant/lib/libMinuit2"{,Math}.a \
        -pthread -o "$scratch/$probe-$variant"
    "$scratch/$probe-$variant" > "$scratch/$probe-$variant.tsv" 2> "$scratch/$probe-$variant.log"
done
