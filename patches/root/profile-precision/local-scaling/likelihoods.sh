#!/usr/bin/env bash
# Build the pinned baseline and centered-steps trial in fresh scratch space.
set -euo pipefail

root=${1:?Usage: likelihoods.sh ROOT IMINUIT SCRATCH}
iminuit=${2:?IMINUIT repository or pinned git archive}
out=${3:?New scratch directory}
shift 3
here=$(cd "$(dirname "$0")" && pwd)
export CMAKE_BUILD_PARALLEL_LEVEL=2
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1

JOBS=2 bash "$here/../build.sh" "$root" "$iminuit" "$out" base
out=$(cd "$out" && pwd)
python=$out/env/bin/python
PYTHONPATH="$out/base" "$python" "$here/../likelihoods.py" --save "$out/base.json" "$@"

source=$out/source-base
(cd "$source" && git apply --whitespace=error "$here/centered-steps.patch")
variant=centered-steps
if [[ ${LOCAL_BRACKET:-0} == 1 ]]; then
    (cd "$source" && git apply --whitespace=error "$here/local-bracket.patch")
    variant=centered-bracket
fi
rsync -rc --delete "$source/math/minuit2/" "$out/py/extern/Minuit2/"
uv pip install --python "$python" --no-build-isolation --no-deps --reinstall-package iminuit \
    --no-cache -C build-dir="$out/wheel" "$out/py"
PYTHONPATH='' "$python" "$here/../likelihoods.py" --save "$out/$variant.json" "$@"
