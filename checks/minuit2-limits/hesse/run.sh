#!/usr/bin/env bash
# Run with a local ROOT clone and write hesse.json to standard output.
set -euo pipefail
root=${1:?Usage: run.sh /path/to/root [--diagnostic|--stress]}
variants=(stock narrow)
case ${2:-} in
    --diagnostic) variants+=(floor step) ;;
    --stress)
        variants=(narrow floor step)
        printf 'variant\tcase\tupper_or_zero_if_free\terror_x\tvalid\tcovariance\tcalls\n'
        ;;
    "") ;;
    *) echo "Unknown option: $2" >&2; exit 2 ;;
esac
commit=13fa4754e611b6dafe036acd253b5e841ea5b4d2
here=$(cd "$(dirname "$0")" && pwd)
base=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks
mkdir -p "$base"
tmp=$(mktemp -d "$base/hesse.XXXXXXXX")
trap 'rm -r "$tmp"' EXIT
git -C "$root" archive "$commit" math/minuit2 math/mathcore/{inc,src} core/foundation/inc LICENSE LGPL2_1.txt | tar -xf - -C "$tmp"
cd "$tmp"
tmp=$PWD
export TMPDIR="$tmp"
export CXX=${CXX:-c++}
cmake -S math/minuit2 -B build -DBUILD_TESTING=OFF -DCMAKE_BUILD_TYPE=Release >&2
for variant in "${variants[@]}"; do
    stock=0
    case "$variant" in
        stock) stock=1 ;;
        narrow) patch -p1 < "$here/../narrow.diff" >&2 ;;
        floor|step) patch -p1 < "$here/$variant.diff" >&2 ;;
    esac
    if [[ ${2:-} == --stress && $variant == floor ]]; then continue; fi
    cmake --build build --parallel 4 --target Minuit2 >&2
    example=hesse
    if [[ ${2:-} == --stress ]]; then example=stress; fi
    "$CXX" -std=c++17 -O3 -DNDEBUG -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
        -Imath/minuit2/inc -Imath/mathcore/inc -Icore/foundation/inc \
        -DSTOCK="$stock" "$here/$example.cpp" build/lib/libMinuit2{,Math}.a -o "$example"
    if [[ $example == stress ]]; then
        ./stress | awk -v label="$variant" '{print label "\t" $0}'
    else
        ./hesse > "$variant.txt"
    fi
done
if [[ ${2:-} == --stress ]]; then exit 0; fi
python3 - "$commit" "$("$CXX" --version | head -n 1)" <<'PY'
import json
import platform
import sys
from pathlib import Path


def results(name):
    for line in Path(name + ".txt").read_text().splitlines():
        upper, error, valid, *calls = map(float, line.split())
        first = calls.pop(0) if name == "stock" else None
        yield upper, first, dict(first=calls[0], error=error, valid=bool(valid), calls=calls)


if Path("step.txt").exists():
    print("upper narrow floor step")
    for group in zip(results("narrow"), results("floor"), results("step"), strict=True):
        print(group[0][0], *(entry["error"] for _, _, entry in group))
    sys.exit()

rows = []
for (b, first, stock), (other, _, narrow) in zip(results("stock"), results("narrow"), strict=True):
    assert b == other
    rows.append(dict(upper=b, stock=stock, narrow=narrow, migradFirst=first))

data = dict(
    provenance=dict(root=sys.argv[1], patch="checks/minuit2-limits/narrow.diff",
                    platform=platform.platform(), compiler=sys.argv[2]),
    input=dict(x=1.5, lower=0, step=0.1, up=1, expectedError=1),
    rows=rows,
)
print(json.dumps(data, indent=2, allow_nan=False))
PY
