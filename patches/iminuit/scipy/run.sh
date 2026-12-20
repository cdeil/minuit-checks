#!/usr/bin/env bash
# Build the public iminuit revision and change one component at a time.
set -euo pipefail
out=${1:-}
if [[ -n $out ]]; then
    mkdir -p "$out"
    out=$(cd "$out" && pwd)
fi
here=$(cd "$(dirname "$0")" && pwd)
tasks="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks"
mkdir -p "$tasks"
work=$(mktemp -d "$tasks/scipy.XXXXXXXX")
trap 'rm -r "$work"' EXIT
cd "$work"
rev=e030ff15a06f50a7f15a3da3422aaa91869c427e
core=035820a70b41c3e29dafa1ea564b884b56ef0599
pr=69784e8243adead44187addc5d2a9c233203d022
mkdir src
curl -fsSL "https://codeload.github.com/scikit-hep/iminuit/tar.gz/$rev" |
    tar xzf - -C src --strip-components=1
mkdir -p src/extern/Minuit2
curl -fsSL "https://codeload.github.com/GooFit/Minuit2/tar.gz/$core" |
    tar xzf - -C src/extern/Minuit2 --strip-components=1
curl -fsSL "https://raw.githubusercontent.com/root-project/root/$pr/math/minuit2/src/MnParameterTransformation.cxx" > transform.cxx
uv venv --python 3.14 env
source env/bin/activate
uv pip install numpy==2.4.6 scipy==1.18.0 pytest
export CMAKE_BUILD_PARALLEL_LEVEL=${JOBS:-6}
build() {
    uv build --python "$VIRTUAL_ENV/bin/python" --wheel --out-dir "$work/$1" src >&2
    python -m zipfile -e "$1"/*.whl "$1"
}
run() {
    local package=$1 name=$2
    shift 2
    echo "Measuring $name" >&2
    PYTHONPATH="$work/$package" python "$here/grid.py" "$@" > "$name.grid"
}
cp src/src/iminuit/minuit.py stock.py
(cd src && git apply --check --whitespace=error-all "$here"/{bounds,hesse-step}.patch)
build base
run base base
run base base-step --step
run base base-power --power
(cd src && git apply "$here/bounds.patch")
cp src/src/iminuit/minuit.py base/iminuit/
run base limits
(cd src && git apply "$here/hesse-step.patch")
build both
PYTHONPATH="$work/both" python -m pytest -o addopts="" -q src/tests/test_scipy.py >&2
run both both
cp stock.py both/iminuit/minuit.py
run both hesse
cp transform.cxx src/extern/Minuit2/src/MnParameterTransformation.cxx
build joint
run joint joint
(cd src && git apply -p3 --include='extern/Minuit2/src/*' --directory=extern/Minuit2 "$here/../../root/scaling/scalar.patch")
grep -q 'std::numeric_limits<double>::min()' src/extern/Minuit2/src/MnPosDef.cxx
build scalar
run scalar scalar
run scalar scalar-step --step
run scalar scalar-power --power
run scalar normalized --normalized
awk -f "$here/score.awk" base.grid base-{step,power}.grid limits.grid hesse.grid both.grid \
    joint.grid scalar.grid scalar-{step,power}.grid normalized.grid
if [[ -n $out ]]; then cp ./*.grid "$out/"; fi
