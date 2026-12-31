#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
for variant in base shrink capped centroid; do
   if [[ ! -x build/minimal-$variant ]]; then continue; fi
   for case in '0 3 1 -3 0 1 1 8 1e-4' '0 4 0.3 1 -1 0.5 0.5 64 1e-4' \
               '0 0 0.003 -1 1 2 2 256 1e-4' '1 4 0.3 -3 0.5 4 4 1000 1e-4'; do
      read -ra args <<< "$case"
      printf '%s ' "$variant"
      "./build/minimal-$variant" "${args[@]}" 2>/dev/null
   done
done
for variant in base shrink capped centroid accounting; do
   if [[ ! -x build/$variant ]]; then continue; fi
   for case in '1 2 2 5 256 1e-4' '1 2 5 73 2000 1e-4' '1 3 2 39 256 1e-8' '0 6 5 24 64 1e-4'; do
      read -ra args <<< "$case"
      printf '%s ' "$variant"
      "./build/$variant" "${args[@]}" 2>/dev/null | tail -n 1
   done
done
