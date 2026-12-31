#!/usr/bin/env bash
# Check point values against a reference independent of the model gradient.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
export ROOTSYS=$(cd "$1" && pwd)
cd "$2"
export DYLD_LIBRARY_PATH="$ROOTSYS/lib:${DYLD_LIBRARY_PATH:-}"
export LD_LIBRARY_PATH="$ROOTSYS/lib:${LD_LIBRARY_PATH:-}"
export CLING_MODULES_CACHE_PATH="$PWD/pcm"
read -r -a flags <<< "$("$ROOTSYS/bin/root-config" --cflags)"
read -r -a libs <<< "$("$ROOTSYS/bin/root-config" --libs)"
for name in base poisson-bin-value; do
    "${CXX:-c++}" "${flags[@]}" -O2 "$src/contributions.cxx" "$name/FitUtil.o" "${libs[@]}" \
        -lMinuit2 -o "$name/contributions"
    "$name/contributions" > "$name/contributions.txt"
done
python3 - <<'PY'
import math
from pathlib import Path


def load(label):
    return [tuple(map(float, s.split())) for s in Path(label, "contributions.txt").read_text().splitlines()]


a = load("base")
b = load("poisson-bin-value")
if len(a) != 4096 or len(b) != 4096:
    raise ValueError("Incomplete sweep")
for x, y in zip(a, b):
    if x[:4] != y[:4] or x[5] != y[5] or not all(map(math.isfinite, x+y)):
        raise ValueError("Inputs or scalar cost changed")
    if max(abs(x[3]-x[2]), abs(x[4]-x[2]-2*x[5]), abs(y[4]-y[2])) > 1e-10:
        raise ValueError("Unexpected value difference")
print("max abs(sum - full) before and after", *(max(abs(r[3]-r[4]) for r in rows) for rows in (a, b)))
print("max abs(sum - reference) after", max(abs(r[4]-r[2]) for r in b))
PY
