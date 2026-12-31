#!/usr/bin/env bash
# Build the Python comparisons from pinned source, outside both repositories.
set -euo pipefail
root=${1:?Usage: build.sh ROOT IMINUIT OUTPUT VARIANT...}
iminuit=${2:?iminuit repository or git archive tar file}
out=${3:?empty output directory}
shift 3
[[ $# -ge 1 ]] || { echo 'Specify at least one variant' >&2; exit 2; }
src=$(cd "$(dirname "$0")" && pwd)
rootref=5a24534344ecfc010308504c07caa97495aa58d6
pre=aeb9e492682a00139eb6cb6d0a1f477e18d848d6
pythonref=27c13b6c2b423f9a4d95aea8b5807d4b6173a768
mkdir -p "$(dirname "$out")"
mkdir "$out"
out=$(cd "$out" && pwd)
export CMAKE_BUILD_PARALLEL_LEVEL=${JOBS:-3}
uv venv --python 3.14 "$out/env"
py=$out/env/bin/python
uv pip install --python "$py" numpy==2.5.5 scipy==1.18.1 scikit-build-core==1.2.1 pybind11==3.1.0 packaging==26.4
mkdir "$out/py"
if [[ -f $iminuit ]]; then
    [[ $(git get-tar-commit-id < "$iminuit") == "$pythonref" ]]
    tar -xf "$iminuit" -C "$out/py"
else
    git -C "$iminuit" archive "$pythonref" | tar -xf - -C "$out/py"
fi

for name in "$@"; do
    ref=$rootref
    patches=()
    case $name in
        release642)
            # The PyPI wheel is a separate release reference, including its vendored ROOT.
            uv pip install --no-deps --python "$py" --target "$out/$name" iminuit==2.34.0
            continue ;;
        pre) ref=$pre ;;
        base|wrapper|old-limits|one-sided|scaled-path|scaled-checked|scaled-checked-refit) ;;
        quartic) patches=("$src/curvature/quartic.patch") ;;
        early|guarded) patches=("$src/experiments/$name.patch") ;;
        axis-only|two-starts) patches=("$src/experiments/guarded.patch" "$src/experiments/$name.patch") ;;
        stencil) patches=("$src/continuation/stencil.patch") ;;
        centered) patches=("$src/local-scaling/centered-steps.patch") ;;
        bracket) patches=("$src/local-scaling/centered-steps.patch" "$src/local-scaling/local-bracket.patch") ;;
        failed-point) patches=("$src/alternative/failed-point-retry.patch" "$src/alternative/bracket-crossing.patch") ;;
        *) echo "Unsupported variant $name" >&2; exit 2 ;;
    esac
    target="$out/source-$name"
    mkdir "$target"
    git -C "$root" archive "$ref" math/minuit2 math/mathcore/{inc,src} core/foundation/inc LICENSE LGPL2_1.txt |
        tar -xf - -C "$target"
    # Matched controls for the bounded fit suite. Only replace this translation unit.
    case $name in
        old-limits) transforms=bd7641b6a810f0b8595165ce104ba3ae27d80e5d ;;
        one-sided) transforms=79810f9b58a8896db60f2444bfd589007c14714d ;;
        *) transforms="" ;;
    esac
    if [[ -n $transforms ]]; then
        path=math/minuit2/src/MnParameterTransformation.cxx
        git -C "$root" show "$transforms:$path" > "$target/$path"
    fi
    if ((${#patches[@]})); then
        for path in "${patches[@]}"; do
            (cd "$target" && git apply --whitespace=error -) < "$path"
        done
    fi
    if [[ $name == scaled-* ]]; then
        "$py" -B "$src/scaled-path/bindings.py" "$target/math/minuit2/src" "$name"
    fi
    cmake -G Ninja -S "$target/math/minuit2" -B "$out/copy-$name" -Dminuit2_standalone=ON \
        -DBUILD_TESTING=OFF > "$out/$name.configure" 2>&1
    mkdir -p "$out/py/extern/Minuit2"
    rsync -rc --delete "$target/math/minuit2/" "$out/py/extern/Minuit2/"
    uv pip install --python "$py" --no-build-isolation --no-deps --reinstall-package iminuit \
        --no-cache -C build-dir="$out/wheel" "$out/py" >"$out/$name.build" 2>&1
    mkdir "$out/$name"
    directory=$("$py" -c 'from pathlib import Path; import iminuit;print(Path(iminuit.__file__).parent)')
    cp -R "$directory" "$out/$name/"
    cmp "$out/py/src/iminuit/minuit.py" "$out/$name/iminuit/minuit.py"
    if [[ $name == wrapper ]]; then
        mkdir "$out/$name/src"
        mv "$out/$name/iminuit" "$out/$name/src/"
        (cd "$out/$name" && git apply --whitespace=error -) < "$src/../../audit-2026-12-30/iminuit-minos-precision-mitigation.patch"
        mv "$out/$name/src/iminuit" "$out/$name/"
    fi
    echo "$name" "$ref"
done
