"""Cross-check objective values, convergence, reported and actual calls."""

import csv
import sys
from pathlib import Path

out = Path(sys.argv[1])
reference = None
for name in ("original", "corrected"):
    for run in (1, 2, 3):
        path = out / f"{name}-Release-{run}.csv"
        with path.open() as stream:
            rows = list(csv.DictReader(stream))
        assert [int(r["fit"]) for r in rows] == list(range(300))
        assert all(int(r["parallel_calls"]) > 0 for r in rows)
        values = [(r["valid"], r["fval"], r["edm"], r["actual"]) for r in rows]
        if reference is None:
            reference = values
        delta = [int(r["actual"]) - int(r["recorded"]) for r in rows]
        changed = sum(a != b for a, b in zip(values, reference, strict=True))
        print(
            name,
            run,
            "miscounted",
            sum(d != 0 for d in delta),
            "lost calls",
            sum(delta),
            "worst",
            max(delta),
            "changed fits",
            changed,
            "valid",
            sum(int(r["valid"]) for r in rows),
        )
        assert not changed
        if name == "corrected":
            assert not any(delta)
