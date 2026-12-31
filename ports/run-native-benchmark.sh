#!/usr/bin/env bash
# Re-run the NativeMinuit matched MIGRAD benchmark on ROOT master.
set -euo pipefail
native_repo=${1:?NativeMinuit.jl Git checkout required}
root_repo=${2:?ROOT Git checkout required}
work=${3:?new scratch directory required}
export JULIA_DEPOT_PATH=${JULIA_DEPOT_PATH:-$work/julia-depot:}
export JULIA_NUM_PRECOMPILE_TASKS=${JULIA_NUM_PRECOMPILE_TASKS:-2}
export JULIA_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
native_ref=af707a511454d7b9b5161fc8c7aa7c207cdbd9aa
collector_ref=39e7dd5dd99dfed795e86db658bc827f9dea2452
root_ref=5a24534344ecfc010308504c07caa97495aa58d6
here=$(cd "$(dirname "$0")" && pwd)
mkdir "$work"
work=$(cd "$work" && pwd)
mkdir "$work/native" "$work/root"

git -C "$native_repo" archive "$native_ref" | tar -xf - -C "$work/native"
if ! git -C "$native_repo" cat-file -e "$collector_ref^{commit}" 2>/dev/null; then
    git -C "$native_repo" fetch --depth 1 origin "$collector_ref"
fi
git -C "$native_repo" archive "$collector_ref" \
    benchmark/compare_readme.py benchmark/readme_julia_bench.jl \
    benchmark/cpp/cpp_readme_bench.cxx benchmark/readme_protocol.json | tar -xf - -C "$work/native"
git -C "$root_repo" archive "$root_ref" math/minuit2 math/mathcore/inc \
    math/mathcore/src core/foundation/inc LICENSE LGPL2_1.txt | tar -xf - -C "$work/root"

python3 - "$work/native/benchmark" "$native_ref" "$root_ref" <<'PY'
import json
import os
from pathlib import Path
import sys

benchmark, native, root = sys.argv[1:]
benchmark = Path(benchmark)
protocol_path = benchmark / "readme_protocol.json"
protocol = json.loads(protocol_path.read_text())
protocol.update(julia_commit=native, cpp_commit=root)
if os.environ.get("PORTS_BENCHMARK_REVERSE") == "1":
    protocol["order"] = [",".join(order.split(",")[::-1]) for order in protocol["order"]]
protocol_path.write_text(json.dumps(protocol, indent=2) + "\n")

# Match the 0.8.1 Julia objective, which hoists these two operations.
collector = benchmark / "cpp/cpp_readme_bench.cxx"
old = "            for(double x:*c_.data) { double d=x-mu; s+=std::log(sigma)+0.5*(d*d)/(sigma*sigma); }"
new = """            const double log_sigma = std::log(sigma);
            const double sigma_squared = sigma * sigma;
            for (double x : *c_.data) {
                const double d = x - mu;
                s += log_sigma + 0.5 * (d * d) / sigma_squared;
            }"""
source = collector.read_text()
assert source.count(old) == 1
collector.write_text(source.replace(old, new))
PY

cmake -S "$work/root/math/minuit2" -B "$work/root-build" \
    -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF
cmake --build "$work/root-build" --parallel 2
c++ -std=c++17 -O3 -DNDEBUG -ffp-contract=off -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
    -I"$work/root/math/minuit2/inc" -I"$work/root/math/mathcore/inc" \
    -I"$work/root/core/foundation/inc" "$work/native/benchmark/cpp/cpp_readme_bench.cxx" \
    "$work/root-build/lib/libMinuit2.a" "$work/root-build/lib/libMinuit2Math.a" \
    -o "$work/cpp_readme_bench"

cp "$here/native-benchmark.Manifest.toml" "$work/native/benchmark/Manifest.toml"
julia --startup-file=no --project="$work/native/benchmark" -e 'using Pkg; Pkg.instantiate()'
python3 "$work/native/benchmark/compare_readme.py" --source "$work/native" \
    --cpp-binary "$work/cpp_readme_bench" \
    --protocol "$work/native/benchmark/readme_protocol.json" --out "$work/results"
