#!/usr/bin/env bash
# Create both environments from the pinned snapshots, keeping setup out of the replay.
set -euo pipefail

src=$(cd "$(dirname "$0")" && pwd)
repo=${1:?Usage: prepare.sh PATH_TO_NATIVEMINUIT EMPTY_OUTPUT_DIRECTORY}
out=${2:?Use a fresh scratch directory}
native=af707a511454d7b9b5161fc8c7aa7c207cdbd9aa

mkdir -p "$(dirname "$out")"
mkdir "$out"
out=$(cd "$out" && pwd)
mkdir "$out/native"
git -C "$repo" archive "$native" | tar -xf - -C "$out/native"
cp "$src/Project.toml" "$src/Manifest.toml" "$out/"
export JULIA_DEPOT_PATH=${JULIA_DEPOT_PATH:-$out/depot}
export JULIA_NUM_THREADS=1 JULIA_NUM_PRECOMPILE_TASKS=1
"${COST_FIT_JULIA:-julia}" --startup-file=no --project="$out" -e 'using Pkg; Pkg.instantiate()'
export UV_CACHE_DIR=${UV_CACHE_DIR:-$out/uv-cache}
uv venv --python 3.14 "$out/venv"
uv pip install --python "$out/venv/bin/python" iminuit==2.34.0 numpy==2.5.5 scipy==1.18.1
