#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
for variant in base shrink; do
   output="build/long-$variant.csv"
   ./build/"$variant" 0 0 30 0 7700 1e-4 --quiet | sed -n '1p' > "$output"
   for api in 0 1; do
      for n in 30 100; do
         budget=$((200 + 100*n + 5*n*n))
         for model in 0 1 2 3 7 8; do
            for trial in 0 4 5 11; do
               ./build/"$variant" "$api" "$model" "$n" "$trial" "$budget" 1e-4 --quiet | tail -n 1
            done
         done
      done
   done >> "$output"
done
python3 compare.py build/long-base.csv build/long-shrink.csv > long-evidence.txt
