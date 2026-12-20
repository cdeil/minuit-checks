#!/usr/bin/env bash
# Build the pinned engine in a temporary directory, independently of any Python installation.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
tasks="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks"
mkdir -p "$tasks"
work=$(mktemp -d "$tasks/seed-iminuit.XXXXXXXX")
trap 'rm -r "$work"' EXIT
cd "$work"
rev=e030ff15a06f50a7f15a3da3422aaa91869c427e
core=035820a70b41c3e29dafa1ea564b884b56ef0599
mkdir src
curl -fsSL "https://codeload.github.com/scikit-hep/iminuit/tar.gz/$rev" |
    tar xzf - -C src --strip-components=1
mkdir -p src/extern/Minuit2
curl -fsSL "https://codeload.github.com/GooFit/Minuit2/tar.gz/$core" |
    tar xzf - -C src/extern/Minuit2 --strip-components=1
uv venv --python 3.14 env
source env/bin/activate
uv pip install numpy==2.5.5 scipy==1.18.1 nlopt==2.11.0
export CMAKE_BUILD_PARALLEL_LEVEL=${JOBS:-5}
for variant in original seed retry; do
    if [[ $variant != original ]]; then
        (cd src && git apply -p3 --exclude='extern/Minuit2/test/*' --directory=extern/Minuit2 \
            "$here/$variant.patch")
    fi
    uv build --python "$VIRTUAL_ENV/bin/python" --wheel --out-dir "$work/$variant" src >&2
    python -m zipfile -e "$variant"/*.whl "$variant"
    echo "$variant"
    export PYTHONPATH="$work/$variant:$here/../../../checks/maps"
    python "$here/fit.py" | grep -E '^(first|passes)'
    python -c 'import methods; methods.METHODS = methods.METHODS[:7]; methods.main()' |
        awk '/ (near|far) / && NF==15 {n+=$4; ok+=$5; bad+=$6}
             END{if(n!=9408) exit 2; print "maps",n,"ok",ok,"valid_miss",bad}'
    unset PYTHONPATH
done
