"""Compare the validity and diagonal errors measured by simplex.cxx."""

import csv
import sys
from collections import Counter
from math import isfinite
from pathlib import Path


def load(path):
    with open(path) as stream:
        return list(csv.DictReader(stream, delimiter=" "))


def passed(r, tol):
    return (
        r["valid"] == "1"
        and r["cov"] == "3"
        and abs(float(r["sd"]) / float(r["exact"]) - 1) <= tol
    )


def compare(rows, other, tol):
    c = Counter()
    lost = []
    for i, (x, y) in enumerate(zip(rows, other, strict=True)):
        if [x[k] for k in list(x)[:14]] != [y[k] for k in list(y)[:14]] or str(i) != x[
            "id"
        ]:
            raise ValueError(f"SIMPLEX mismatch at row {i}")
        c["fits"] += 1
        if x["good"] != "1":
            continue
        c["simplex"] += 1
        c["bad_count"] += y["actual"] != y["recorded"]
        c["extra"] += int(y["actual"]) - int(x["actual"])
        c["changed"] += x != y
        c["new_nonfinite"] += int(y["nonfinite"]) > int(x["nonfinite"])
        if not isfinite(float(y["exact"])):
            c["singular"] += 1
            continue
        a, b = passed(x, tol), passed(y, tol)
        c["old"] += a
        c["new"] += b
        c["gain"] += b and not a
        if a and not b:
            c["loss"] += 1
            lost.append(i)
        c["new_wrong"] += (
            x["valid"] != "1" and y["valid"] == "1" and y["cov"] == "3" and not b
        )
    return dict(c), lost[:8]


if __name__ == "__main__":
    base = load(sys.argv[1])
    for name in sys.argv[2:]:
        data = load(name)
        for t in (0.02, 0.005, 0.001):
            print(Path(name).stem, t, *compare(base, data, t))
