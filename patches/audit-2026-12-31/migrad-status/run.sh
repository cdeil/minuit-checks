#!/usr/bin/env bash
# Run in the standalone scratch directory after check.sh base and check.sh migrad-status.
set -euo pipefail
topic=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
probe="$topic/../../root/validation-1231/probe.sh"
out=${1:-migrad-status-measurement}
mkdir -p "$out"
bash "$probe" base "$topic/probe.cxx" "$out/base"
bash "$probe" migrad-status "$topic/probe.cxx" "$out/migrad-status" -DCHECK_MIGRAD_INFO
"$out/base" > "$out/base.txt"
"$out/migrad-status" > "$out/migrad-status.txt" 2> "$out/diagnostics.txt"
cmp "$out/base.txt" "$out/migrad-status.txt"
PYTHONDONTWRITEBYTECODE=1 python3 - "$out/base.txt" "$out/diagnostics.txt" <<'PY'
import sys
from collections import Counter
from pathlib import Path

rows = [line.split() for line in Path(sys.argv[1]).read_text().splitlines()]
diagnostics = [line.split() for line in Path(sys.argv[2]).read_text().splitlines()]
fits = [row for row in rows if row[0] != "H"]
assert len(fits) == 3116 and len(fits) == len(diagnostics)
assert all(row[0] == diag[0] for row, diag in zip(fits, diagnostics))
valid = [row for row in fits if row[1] == "1"]
print("fits", len(fits), "valid", len(valid), "valid with known excess <= 0.002",
      sum(float.fromhex(row[9]) <= 0.002 for row in valid))
print("explicit HESSE results", len(rows) - len(fits))
print("MIGRAD passes", sorted(Counter(int(row[10]) for row in fits).items()))
stops = ("unavailable", "EDM goal", "zero gradient", "line-search stagnation", "call limit",
         "non-positive-definite", "NaN EDM")
decisions = ("unavailable", "at goal", "within relaxed goal", "above relaxed goal")
print("last pass stops", dict(Counter(stops[int(diag[1])] for diag in diagnostics)))
print("final EDM decisions", dict(Counter(decisions[int(diag[2])] for diag in diagnostics)))
print("machine-limit checks (pass, internal HESSE)",
      sorted(Counter(tuple(map(int, diag[3:5])) for diag in diagnostics).items()))
print("stagnation, relaxed acceptance and both machine checks",
      sum(diag[1:] == ["3", "2", "1", "1"] for diag in diagnostics))
PY
