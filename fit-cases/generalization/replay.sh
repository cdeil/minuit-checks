#!/usr/bin/env bash
# Run in a fresh directory, or under a directory of bindings built by profile-precision/build.sh.
set -euo pipefail
out=${1:?Usage: replay.sh OUTPUT [COMPARISON_BINDINGS]}
bindings=${2:-}
export PYTHONDONTWRITEBYTECODE=1 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p "$out"
out=$(cd "$out" && pwd)
if [[ -n "$bindings" ]]; then bindings=$(cd "$bindings" && pwd); fi
cd "$(dirname "$0")"/..
shasum -a 256 -c generalization/frozen.sha256
shasum -a 256 -c generalization/inputs.sha256
if [[ -z ${PYTHON:-} ]]; then
    uv venv --python 3.14 "$out/env"
    PYTHON="$out/env/bin/python"
    uv pip install --python "$PYTHON" iminuit==2.34.0 numpy==2.5.5 scipy==1.18.1
fi
"$PYTHON" -c 'import iminuit, numpy, scipy
assert (iminuit.__version__, numpy.__version__, scipy.__version__) == ("2.34.0", "2.5.5", "1.18.1")'
policies=(generalization/*.py experiments/*.py ../skills/evaluation/policies/*.py)
if [[ -n "$bindings" ]]; then
    for name in release642 old-limits one-sided base; do
        export PYTHONPATH="$bindings/$name"
        "$PYTHON" -c 'import sys, pathlib, iminuit._core as c
assert pathlib.Path(c.__file__).resolve().is_relative_to(pathlib.Path(sys.argv[1]))' "$PYTHONPATH"
        "$PYTHON" drive.py --suite bounded "${policies[@]}" --output "$out/$name.jsonl"
    done
else
    for group in main holdout classic bounded; do
        "$PYTHON" drive.py --suite "$group" "${policies[@]}" --output "$out/$group-all.jsonl"
    done
fi
