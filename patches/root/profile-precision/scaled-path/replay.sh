#!/usr/bin/env bash
# Replay the scientific comparisons with one build and environment-selected recovery.
set -euo pipefail
cd "$(dirname "$0")"
out=${1:-results}
mkdir -p "$out"
py=${PYTHON:-python3}
research=${MINUIT_RESEARCH:-"$HOME/code/projects/minuit-checks/patches/root/profile-precision"}
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
unset MINUIT_CONTINUATION_MODE MINUIT_CONTINUATION_LOG MINUIT_CONTINUATION_RIDGE MINUIT_CONTINUATION_GRAD_ERROR

run() {
    local mode=$1
    shift
    MINUIT_CONTINUATION_MODE=$mode "$@"
}

bash build.sh
for mode in base scaled-stop; do
    run "$mode" ./convex-shoulder 1 > "$out/strict-$mode.tsv"
    run "$mode" ./shoulders 1 > "$out/shoulder-$mode.tsv"
    run "$mode" ./oblique 1 30000 949 > "$out/oblique-$mode.tsv"
    run "$mode" ./smooth > "$out/smooth-$mode.csv"
    run "$mode" ./budgets > "$out/budgets-$mode.tsv"
done
./convex-shoulder 0 > "$out/strict-double.tsv"
./shoulders 0 > "$out/shoulder-double.tsv"
./oblique 0 30000 949 > "$out/oblique-double.tsv"
./hidden base > "$out/hidden-base.txt"
run scaled-stop ./hidden profile-quartic > "$out/hidden-scaled-stop.txt"
run scaled-stop ./wells > "$out/stiff-wells-scaled-stop.txt"
"$py" -B score_strict.py "$out"/strict-{base,scaled-stop,double}.tsv > "$out/strict-score.txt"
"$py" -B "$research/independent/score-shoulder.py" "$out"/shoulder-{base,scaled-stop,double}.tsv > "$out/shoulder-score.txt"
"$py" -B score_replay.py "$out" > "$out/cxx-score.txt"

if [[ ${SKIP_PYTHON:-0} == 1 ]]; then
    exit 0
fi
for mode in base scaled-stop; do
    run "$mode" "$py" -B likeness.py --count "${COUNT:-2000}" --contours > "$out/likelihood-$mode.jsonl"
    run "$mode" "$py" -B nearby_contours.py --nearby > "$out/twobin-$mode.jsonl"
    run "$mode" "$py" -B convex_panel.py --panel > "$out/convex-$mode.jsonl"
done
MINUIT_CONTINUATION_RIDGE=.3 MINUIT_CONTINUATION_GRAD_ERROR=.0001 \
    run ridge-level "$py" -B convex_panel.py --panel > "$out/convex-ridge-level.jsonl"
run convex-level "$py" -B convex_panel.py > "$out/twobin-convex-level-minos.jsonl"
run base "$py" -B convex_panel.py --panel --rounded > "$out/convex-rounded-base.jsonl"
MINUIT_CONTINUATION_RIDGE=.3 MINUIT_CONTINUATION_GRAD_ERROR=.0001 \
    run ridge-level "$py" -B convex_panel.py --panel --rounded > "$out/convex-rounded-ridge-level.jsonl"
"$py" -B likeness.py --compare "$out"/likelihood-{base,scaled-stop}.jsonl --level-only > "$out/likelihood-score.txt"
"$py" -B pair.py "$out" "${COUNT:-2000}" > "$out/pairs.txt"
if [[ ${EXACT:-0} == 1 ]]; then
    "$py" -B likeness.py --compare "$out"/likelihood-{base,scaled-stop}.jsonl > "$out/exact.txt"
fi
"$py" -B nearby_contours.py --compare "$out"/twobin-{base,scaled-stop}.jsonl > "$out/twobin-score.txt"
"$py" -B convex_panel.py --compare "$out"/convex-{base,scaled-stop}.jsonl > "$out/convex-score.txt"
"$py" -B convex_panel.py --compare "$out"/convex-{base,ridge-level}.jsonl > "$out/convex-ridge-score.txt"
"$py" -B convex_panel.py --compare "$out"/convex-rounded-{base,ridge-level}.jsonl > "$out/convex-rounded-ridge-score.txt"
