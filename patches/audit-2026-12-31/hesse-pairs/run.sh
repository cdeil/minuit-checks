#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
b=${MINUIT_BASE:?Set MINUIT_BASE to the standalone validation directory}
py=${PYTHON:-python3}
variants=(base reuse reusecompare ratio target central stablearith sym symcheck)
"$py" -B make.py
bash build.sh witness "${variants[@]}"
./witness > witness.tsv
if [[ ${1:-} == sweep ]]; then
   for v in "${variants[@]}"; do
      ./$v > "$v.tsv"
      ./$v held > "held-$v.tsv"
   done
   "$py" -B score.py "${variants[@]}" > summary.tsv
   HESSE_SCORE_PREFIX=held- "$py" -B score.py "${variants[@]}" > held-summary.tsv
   for v in "${variants[@]}"; do
      rm "$v.tsv" "held-$v.tsv"
   done
fi
{
   for v in "${variants[@]}"; do
      for budget in 10 14 15 16 17 18 19 20 21 22 23; do
         ./$v one 2 3 1 0.3 1e7 0 0 1 0 1 "$budget" 0 0 0 0 |
            awk -v v="$v" 'NR==2 {print v,$12,$16,$20,$21,$24,$25}'
      done
   done
} > budget.tsv
{
   for bound in 0 1 2 3; do
      for v in "${variants[@]}"; do
         ./$v one 2 3 1 0.3 1e7 0 0 1 "$bound" 1 0 0 0 0 0 |
            awk -v v="$v" 'NR==2 {print v,$10,$16,$18,$19,$20,$21,$24}'
      done
   done
} > bounds.tsv
{
   for v in "${variants[@]}"; do
      ./$v one 2 3 1 0.3 1e7 0 0 1 0 1 0 0 0 0 0 |
         awk -v v="$v" 'NR==2 {print v,"mixed",$16,$20,$21,$22,$23,$24}'
      ./$v one 2 7 1 0.5 1e5 0 0 1 0 1 0 0 0 0 0 |
         awk -v v="$v" 'NR==2 {print v,"poisson-normalized",$16,$20,$21,$22,$23,$24}'
      ./$v one 2 0 1 .99999 1e7 0 0 1 0 1 0 0 0 0 0 |
         awk -v v="$v" 'NR==2 {print v,"quadratic-1e7",$16,$20,$21,$22,$23,$24}'
      ./$v one 2 0 1 .99999 1e9 0 0 1 0 1 0 0 0 0 0 |
         awk -v v="$v" 'NR==2 {print v,"quadratic-1e9",$16,$20,$21,$22,$23,$24}'
      ./$v one 2 0 1 .3 0 0 0 1000 0 1 0 1 1e-7 0 0 |
         awk -v v="$v" 'NR==2 {print v,"quantized-default-prec",$16,$20,$21,$22,$23,$24}'
      ./$v one 2 0 1 .3 0 0 0 1000 0 1 0 1 1e-7 1 0 |
         awk -v v="$v" 'NR==2 {print v,"quantized-known-prec",$16,$20,$21,$22,$23,$24}'
   done
} > cases.tsv
