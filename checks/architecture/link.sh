#!/usr/bin/env bash
# Inspect actual archive members selected by the Apple linker for three clients.
set -euo pipefail
cd "$(dirname "$0")"
here=$PWD
out="$here/../../docs/architecture/link.json"
tasks="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks"
mkdir -p "$tasks"
base=$(mktemp -d "$tasks/link.XXXXXXXX")
trap 'rm -r "$base"' EXIT
cd "$base"
download() {
    curl -fsSL --retry 3 "https://codeload.github.com/$1/tar.gz/$2" -o source.tar.gz
    echo "$3  source.tar.gz" | shasum -a 256 -c -
    mkdir -p "$4"
    tar -xf source.tar.gz -C "$4" --strip-components=1
}
download scikit-hep/iminuit 382dc9c54cd93ac9aa3e250bfe1020241637b0a4 \
    74c27a03133fd4a32f7e5db6ac59d89ff8ba9747eca7eaa85c8dc2a58319b929 iminuit
download GooFit/Minuit2 035820a70b41c3e29dafa1ea564b884b56ef0599 \
    fe1ca937729b7cb02508ea0850f85999b5e33188bc49772e5f9232bbfc125c97 iminuit/extern/Minuit2
uv venv --python 3.13 env
source env/bin/activate
uv pip install pybind11==3.0.4
cmake -S iminuit -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DSKBUILD=1 \
    "-Dpybind11_DIR=$(python -m pybind11 --cmakedir)" \
    "-DCMAKE_MODULE_LINKER_FLAGS=-Wl,-map,$PWD/core.map"
cmake --build build --parallel 4 --target _core
mv core.map original.map
cp build/_core*.so original.so
lib=build/extern/Minuit2/src
ar -t "$lib/libMinuit2.a" > members
clang++ -O3 -flto=thin -std=c++17 -DNDEBUG -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
    -Iiminuit/extern/Minuit2/inc "$here/migrad.cpp" "$lib/libMinuit2.a" \
    "$lib/math/libMinuit2Math.a" -Wl,-map,migrad.map -o migrad
./migrad
# Isolate one binding, only in the temporary source copy.
rm iminuit/src/scan.cpp
sed '/bind_scan(/d' iminuit/src/main.cpp > main.cpp
mv main.cpp iminuit/src/main.cpp
cmake --build build --parallel 4 --target _core
python - <<'PY' > results.json
import json
import re
import subprocess
from pathlib import Path


def objects(target):
    text = Path(target + ".map").read_text()
    return sorted(set(re.findall(r"libMinuit2\.a\((\w+)\.cxx\.o\)", text)))


def code_size(path):
    report = subprocess.check_output(["size", "-m", path], text=True)
    return int(re.search(r"Section __text: (\d+)", report)[1])


members = sorted(re.findall(r"^(\w+)\.cxx\.o$", Path("members").read_text(), re.M))
results = {
    "archive": members,
    "migrad": objects("migrad"),
    "extension": objects("original"),
    "no_scan": objects("core"),
    "text_bytes": {
        "extension": code_size("original.so"),
        "no_scan": code_size(next(Path("build").glob("_core*.so"))),
    },
}
for name in ("migrad", "extension", "no_scan"):
    assert set(results[name]) <= set(members) and "VariableMetricBuilder" in results[name]
assert "ScanBuilder" in results["extension"] and "ScanBuilder" not in results["no_scan"]
print(json.dumps(results, indent=2))
PY
case "${1:---check}" in
    --write) cp results.json "$out" ;;
    --check) diff -u "$out" results.json ;;
    *) echo "Use --check or --write" >&2; exit 2 ;;
esac
