#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 3 ]]; then
    printf 'Usage: %s PYTHON IMINUIT_SOURCE OUTPUT_DIRECTORY\n' "$0" >&2
    exit 2
fi

python=$(command -v "$1")
if [[ "$python" != /* ]]; then
    python="$PWD/$python"
fi
source_dir=$(cd "$2" && pwd)
mkdir -p "$3"
output=$(cd "$3" && pwd)
notes=$(cd "$(dirname "$0")/../../.." && pwd)

export NUMBA_NUM_THREADS=6
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1

fit_cases=()
for events in 10 1000 100000 1000000; do
    fit_cases+=(
        "bench/test_cost.py::test_minuit_UnbinnedNLL[False-${events}]"
        "bench/test_cost.py::test_minuit[True-False-${events}]"
        "bench/test_cost.py::test_minuit_cfunc[${events}]"
        "bench/test_cost.py::test_minuit_parallel_fastmath[False-${events}]"
    )
done

cost_cases=()
for events in 10 1000000; do
    for lib in numba_stats scipy.stats; do
        cost_cases+=("bench/test_cost.py::test_nll[${lib}-${events}]")
    done
done

cd "$source_dir"
"$python" -m pytest "${fit_cases[@]}" "${cost_cases[@]}" \
    --benchmark-warmup=on --benchmark-min-rounds=7 \
    --benchmark-json="$output/cost.json"
"$python" doc/plots/bench.py >"$output/optimizers.csv"

cd "$output"
"$python" "$notes/checks/roofit.py"
"$python" "$notes/patches/iminuit/fit-benchmarks/check-agreement.py" "$source_dir" \
    > "$output/agreement.csv"
"$python" "$notes/patches/iminuit/fit-benchmarks/collect-timings.py" "$output/cost.json" \
    > "$output/cost.csv"
