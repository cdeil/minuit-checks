#!/usr/bin/env bash
# The Python sources change. Run both against the same compiled extension.
set -euo pipefail

src=$(cd "$(dirname "$0")" && pwd)
repo=${1:?Usage: poisson.sh IMINUIT_GIT_OR_ARCHIVE FRESH_DIRECTORY NUMPY_PYTHON NUMBA_PYTHON}
out=${2:?Use a fresh scratch directory}
no_jit=${3:?Python with pytest and iminuit 2.34.0, without Numba}
jit=${4:?Python with pytest, iminuit 2.34.0 and Numba}
pin=27c13b6c2b423f9a4d95aea8b5807d4b6173a768
mkdir -p "$(dirname "$out")"
mkdir "$out"
out=$(cd "$out" && pwd)
mkdir "$out/base"
if [[ -f $repo ]]; then
    [[ $(git get-tar-commit-id < "$repo") == "$pin" ]]
    tar -xf "$repo" -C "$out/base"
else
    git -C "$repo" archive "$pin" | tar -xf - -C "$out/base"
fi
cp -R "$out/base" "$out/candidate"
(cd "$out/candidate"
    git apply --whitespace=error "$src/../../patches/iminuit/dec31/poisson-deviance-scale.patch"
    git apply --whitespace=error "$src/poisson-fit-test.patch"
)

export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export NUMBA_CACHE_DIR="$out/numba" MPLCONFIGDIR="$out/matplotlib" QT_QPA_PLATFORM=offscreen
for backend in numpy numba; do
    python=$no_jit
    if [[ $backend == numba ]]; then python=$jit; fi
    "$python" -I - "$out" <<'PY'
import importlib.metadata
import shutil
import sys
from pathlib import Path
import iminuit._core

assert importlib.metadata.version("iminuit") == "2.34.0"
core = Path(iminuit._core.__file__)
for name in "base", "candidate":
    dest = Path(sys.argv[1]) / name / "src/iminuit"
    for path in core, core.with_name("_version.py"):
        shutil.copyfile(path, dest / path.name)
PY
    for name in base candidate; do
        options=()
        if [[ $name == candidate ]]; then options=(--expect-pass); fi
        log="$out/$name-$backend.log"
        code=0
        PYTHONPATH="$out/$name/src" "$python" -m pytest -q -p no:cacheprovider -o addopts= \
            "$out/candidate/tests/test_cost.py" -k test_ExtendedBinnedNLL_large_count_hesse \
            > "$log" 2>&1 || code=$?
        printf '%s %s ' "$backend" "$name"
        tail -n 1 "$log"
        if [[ $name == base ]]; then
            [[ $code == 1 ]] && grep -q '^2 failed' "$log" || exit 1
        else
            [[ $code == 0 ]] && grep -q '^2 passed' "$log" || exit 1
        fi
        PYTHONPATH="$out/$name/src" "$python" "$src/poisson_grid.py" "$backend" \
            ${options[@]+"${options[@]}"} > "$out/grid-$name-$backend.csv"
    done
done
