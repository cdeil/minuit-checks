#!/usr/bin/env bash
set -euo pipefail

data=${MINUIT_CHECKS_DATA:-"$HOME/data/minuit-checks"}
builds=${1:-"$data/tasks/night-1231"}
scratch=${2:-"$data/tasks/range-1231"}
candidate=${3:-bracket-limit-hit}
source_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
mkdir -p "$scratch"

flags=(-std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes
    -I"$builds/base/math/mathcore/inc" -I"$builds/base/core/foundation/inc")
for variant in base "$candidate"; do
    archive="$builds/bin/$variant"
    c++ "${flags[@]}" -I"$archive/inc" "$source_dir/profile.cxx" \
        "$archive/lib/libMinuit2.a" "$archive/lib/libMinuit2Math.a" -pthread -o "$scratch/range-$variant"
    "$scratch/range-$variant" > "$scratch/range-$variant.tsv"
    "$scratch/range-$variant" --grid > "$scratch/range-$variant-grid.tsv"
done

python3 - "$scratch" "$candidate" <<'PY'
import csv
import sys
from collections import Counter
from pathlib import Path

directory = Path(sys.argv[1])
candidate = sys.argv[2]

def rows(variant, suffix=""):
    with (directory / f"range-{variant}{suffix}.tsv").open() as stream:
        return list(csv.DictReader(stream, delimiter="\t"))

def status(row):
    if row["valid"] == "0":
        return "call limit" if row["at_maxfcn"] == "1" else "invalid"
    return "bound" if row["at_limit"] == "1" else "valid"

def score(row):
    if row["valid"] == "0":
        return "invalid"
    endpoint = float(row["endpoint"])
    if endpoint < float(row["low"]) - 1e-14 or endpoint > float(row["high"]) + 1e-14:
        return "outside"
    return "correct" if abs(endpoint - float(row["reference"])) <= 0.005 else "wrong"

def label(row):
    return [row[key] for key in ["low", "high", "nuisance", "tilt", "analytic", "maxcalls", "direction"]]

def summary(row):
    calls = row["reported_calls"] + "/" + row["observed_calls"]
    return f"{status(row)} {float(row['endpoint']):.8f} {calls}"

print("low\thigh\tnuisance\ttilt\tanalytic\tmaxcalls\tdirection\treference\tbase status endpoint calls\tcandidate status endpoint calls")
for base, patched in zip(rows("base"), rows(candidate), strict=True):
    assert label(base) == label(patched)
    print(*label(base), base["reference"], summary(base), summary(patched), sep="\t")

counts = Counter()
for base, patched in zip(rows("base", "-grid"), rows(candidate, "-grid"), strict=True):
    assert label(base) == label(patched)
    counts[score(base), score(patched)] += 1
print("\nBaseline → candidate (public MINOS grid, number of sides)")
for (before, after), count in sorted(counts.items()):
    print(f"{before} → {after}: {count}")
print("Calls are reported/observed. TSV files include counts of nonfinite and out-of-bounds inputs.")
PY
