#!/usr/bin/env bash
# The reference contains the pinned validation archive and standalone libraries.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
reference=$(cd "${1:?Supply the standalone build directory}" && pwd)
out="$reference/simplex-shrink-study"
mkdir -p "$out"
cp "$src"/*.py "$src"/*.cxx "$src"/{run,witnesses,long-budgets}.sh "$src"/simplex-shrink.patch "$out/"
cp "$src/../variants/combined-fallback-calls.patch" "$out/"
cd "$out"
ALTERNATIVES=1 MINIMAL_SWEEP=1 bash run.sh "$reference"
bash long-budgets.sh
cat minimal-summary.txt
