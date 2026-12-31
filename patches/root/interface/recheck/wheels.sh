#!/usr/bin/env bash
# Build the state adapters and compare the serialized fields before and after each refit.
set -euo pipefail

src=$(cd "$(dirname "$0")" && pwd)
root=${1:?Usage: wheels.sh ROOT_CHECKOUT IMINUIT_ARCHIVE FRESH_DIRECTORY}
archive=${2:?Use git archive of iminuit 27c13b6}
output=${3:?Choose a new scratch directory}
test "$(git get-tar-commit-id < "$archive")" = 27c13b6c2b423f9a4d95aea8b5807d4b6173a768
mkdir -p "$(dirname "$output")"
mkdir "$output"
output=$(cd "$output" && pwd)
root=$(cd "$root" && pwd)
cp "$archive" "$output/iminuit.tar"
cd "$output"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
export CMAKE_BUILD_PARALLEL_LEVEL=${JOBS:-2}
if [[ -z ${PYTHON:-} ]]; then
    uv venv --python 3.14 env
    PYTHON=$PWD/env/bin/python
    uv pip install --python "$PYTHON" numpy==2.5.5
fi
mkdir root
git -C "$root" archive 5a24534344ecfc010308504c07caa97495aa58d6 \
    math/minuit2 math/mathcore/{inc,src} core/foundation/inc LICENSE LGPL2_1.txt | tar -xf - -C root
cmake -S root/math/minuit2 -B cmake -Dminuit2_standalone=ON -DBUILD_TESTING=OFF > configure.log 2>&1

function replay_state {
    local variant=$1
    shift
    PYTHONPATH="$output/$variant/site" "$PYTHON" "$src/pickle_state.py" "$@"
}

variants=(baseline restored equality combined)
for variant in "${variants[@]}"; do
    mkdir -p "$variant/source/extern" "$variant/wheels"
    tar -xf iminuit.tar -C "$variant/source"
    mkdir -p "$variant/source/extern/Minuit2"
    cp -R root/math/minuit2/. "$variant/source/extern/Minuit2"
    for topic in restore equality; do
        case "$variant/$topic" in
            restored/restore|combined/restore) patch=restore-fit ;;
            equality/equality|combined/equality) patch=equality-state ;;
            *) continue ;;
        esac
        (cd "$variant/source/extern/Minuit2" && git apply --whitespace=error -p3 "$src/../challenge/$patch.patch")
        "$PYTHON" "$src/adapt_iminuit.py" "$topic" "$variant/source"
    done
    echo "Building $variant"
    uv build --wheel --python "$PYTHON" --out-dir "$output/$variant/wheels" "$variant/source" > "$variant/build.log" 2>&1
    uv pip install --python "$PYTHON" --no-deps --target "$variant/site" "$variant"/wheels/*.whl > "$variant/install.log" 2>&1
    PYTHONPATH="$output/$variant/site" "$PYTHON" -c 'from pathlib import Path
import iminuit._core as c, sys
assert Path(c.__file__).resolve().is_relative_to(Path(sys.argv[1]).resolve())' "$variant/site"
    replay_state "$variant" write "$variant.pkl"
done
for writer in "${variants[@]}"; do
    for reader in "${variants[@]}"; do
        file="$reader/from-$writer.txt"
        replay_state "$reader" read "$writer.pkl" > "$file"
        grep '^fit ' "$file" > "$file.fits"
        test "$(wc -l < "$file.fits")" -eq 108
        cmp "baseline/from-baseline.txt.fits" "$file.fits"
        echo "$writer -> $reader"
        tail -3 "$file"
    done
done
