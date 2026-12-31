"""Independently score the shifted wells and the wrapper's automatic refits."""

import sys
from collections import Counter
from math import isfinite, sqrt
from pathlib import Path


def load(path):
    rows = {}
    for line in Path(path).read_text().splitlines():
        label, *fields = line.split()
        if label == "case":
            key = tuple(map(float, fields))
            assert key not in rows
            rows[key] = {}
        else:
            assert label in ("wrapper-fit", "wrapper-minos") and label not in rows[key]
            rows[key][label] = fields
    assert len(rows) == 4356
    for row in rows.values():
        assert ("wrapper-minos" in row) == (row["wrapper-fit"][0] == "1")
    return rows


def score(key, row):
    if "wrapper-minos" not in row:
        return Counter()
    ok, _, value, _, x, y, _, _, lo, hi, calls, nonfinite, _ = map(
        float, row["wrapper-minos"]
    )
    rounded, offset, scale, _, c = key
    e = (x - c * y * y) * sqrt(scale)
    t = y * y
    check = offset + e**2 + t * (1 - 5 * t + 3 * t * t)
    # Allow for rounding and the order of arithmetic in C++.
    tol = (2e-7 if rounded else 1e-12) * max(1, abs(check))
    ok = bool(ok)
    consistent = isfinite(check) and abs(value - check) <= tol
    near = abs(e) <= 0.03 and abs(abs(y) - 1) <= 0.03 / 4
    left = sqrt((5 - sqrt(13)) / 6) - 1
    right = sqrt((5 + sqrt(13)) / 6) - 1
    if y < 0:
        left, right = -right, -left
    good_errors = abs(lo / left - 1) <= 0.03 and abs(hi / right - 1) <= 0.03
    return Counter(
        calls=int(calls),
        nonfinite=int(nonfinite),
        ok=bool(ok),
        center=near,
        eligible=1,
        inconsistent=not consistent,
        inconsistent_success=ok and not consistent,
        good=ok and near and consistent and good_errors,
    )


def main(first, second):
    base, trial = load(first), load(second)
    assert base.keys() == trial.keys()
    print(second)
    for rounded in (0, 1):
        a, b, delta = Counter(), Counter(), Counter()
        for key in base:
            if key[0] != rounded:
                continue
            assert base[key]["wrapper-fit"] == trial[key]["wrapper-fit"]
            old, new = score(key, base[key]), score(key, trial[key])
            a.update(old)
            b.update(new)
            delta["changed"] += base[key] != trial[key]
            for outcome in ("good", "ok", "inconsistent_success"):
                delta[outcome + " lost"] += old[outcome] > new[outcome]
                delta[outcome + " gained"] += old[outcome] < new[outcome]
        print("rounded", rounded, dict(a), dict(b), dict(delta))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    main(*sys.argv[1:])
