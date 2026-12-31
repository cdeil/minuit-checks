"""Check what the first profile leaves behind and what a second request sees."""

import math
import sys
from collections import Counter
from pathlib import Path


def load(directory, case, variant, ncol):
    rows = {}
    for line in (directory / f"{case}-{variant}.txt").read_text().splitlines():
        fields = line.split()
        assert len(fields) == ncol and int(fields[0]) not in rows
        rows[int(fields[0])] = fields
    return rows


def pair(directory, case, ncol):
    left, right = (
        load(directory, case, n, ncol) for n in ("base", "minos-retry-state")
    )
    assert left.keys() == right.keys()
    return left, right


def same(a, b):
    return math.isclose(float(a), float(b), rel_tol=0, abs_tol=1e-12)


def check(directory):
    before, after = pair(directory, "first", 20)
    assert set(before) == set(range(1620))
    counts = Counter()
    for i, original in before.items():
        new = after[i]
        # Inputs, status, MINOS errors, actual calls, trace fingerprint,
        # returned coordinates and evaluation at these coordinates.
        assert original[:14] == new[:14], (i, original, new)
        assert same(new[13], new[14])
        assert new[16] == "0" and new[19] == "1"
        assert int(new[15]) == (2 if new[1] == "2" else 1)
        if original[16] == "1":
            assert original[4] == "0" and int(original[6]) & 8
            counts["restored setting " + original[1]] += 1
            counts["previously inconsistent objective"] += not same(
                original[13], original[14]
            )
        else:
            assert original == new
            counts["unchanged"] += 1
    print(len(before), dict(counts))
    counts.clear()
    left, right = pair(directory, "next", 12)
    for i, new in right.items():
        old = left[i]
        assert old[:4] == new[:4]
        assert same(new[7], new[8]) and new[10] == "0"
        assert int(new[9]) == (2 if new[1] == "2" else 1)
        counts["old success"] += int(old[4])
        counts["new success"] += int(new[4])
        counts["old evaluated"] += int(old[11]) > 0
        counts["new evaluated"] += int(new[11]) > 0
        counts["new within .01 of x=2 after reflection"] += (
            abs(float(new[6]) - 2) < 0.01
        )
    print(len(left), dict(counts))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    check(Path(sys.argv[1]))
