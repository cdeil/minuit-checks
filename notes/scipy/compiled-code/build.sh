#!/bin/bash
# Build SciPy with sanitizers in scipy/optimize only. Linux, gcc, uv, pkg-config.
# usage: build.sh <scipy checkout with submodules> <scratch dir> <name>
# SAN=thread and PY=3.14t give a ThreadSanitizer build with free-threaded Python.
set -eu
src=$(realpath "$1"); dir=$(realpath "$2"); name=$3; here=$(realpath "$(dirname "$0")")
cp "$here/san-cc.sh" "$dir/san-cc"; cp "$here/san-cc.sh" "$dir/san-c++"; chmod +x "$dir"/san-c*
venv=$dir/venv-$name
[ -d "$venv" ] || uv venv -q --python "${PY:-3.14.10}" "$venv"
uv pip install -q --python "$venv" "numpy<2.9" meson meson-python ninja "cython<3.4" "pybind11<3.2" \
    "pythran<0.20" pytest pytest-timeout hypothesis threadpoolctl scipy-openblas32 pooch mpmath
export PATH=$venv/bin:$PATH
mkdir -p "$dir/pc"
python -c 'import scipy_openblas32 as o; print(o.get_pkg_config())' > "$dir/pc/scipy-openblas.pc"
export PKG_CONFIG_PATH=$dir/pc CC=$dir/san-cc CXX=$dir/san-c++
cd "$src"
meson setup "$dir/build-$name" --prefix="$dir/inst-$name" --buildtype=release \
    -Dblas=scipy-openblas -Dlapack=scipy-openblas -Db_lundef=false -Dpython.install_env=prefix
ninja -C "$dir/build-$name" -j "${JOBS:-14}"
meson install -C "$dir/build-$name" --quiet
