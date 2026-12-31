#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
path_dir=${MINUIT_SCALED_PATH:?}
py=${PYTHON:-python3}
panel=${1:-published}
mode=${2:-prefer}
export MINUIT_CONTINUATION_MODE=scaled-stop PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
if [[ $mode == base ]]; then
    export MINUIT_CONTINUATION_MODE=base
fi
export MINUIT_CONTOUR_MODE=$mode
case "$panel" in
    published) "$py" -B replay.py --count "${COUNT:-2000}" ;;
    single) "$py" -B replay.py --count "${COUNT:-100}" ;;
    nearby) PYTHONPATH="$PWD:$path_dir" "$py" -B -c 'from nearby_contours import main; main()' --nearby ;;
    smooth) ./smooth ;;
    wells) "$py" -B wells.py ;;
    vertex-count) "$py" -B replay.py --count "${COUNT:-30}" --points "${POINTS:-16}" ;;
    *) echo "Unknown panel $panel" >&2; exit 2 ;;
esac
