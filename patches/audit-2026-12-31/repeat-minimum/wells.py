"""Compare the well chains against the reference. Count gains and losses.

Usage: wells.py DIRECTORY VARIANT
"""

import sys
from collections import Counter, defaultdict
from pathlib import Path


def load(path):
    fits = defaultdict(list)
    for line in path.read_text().splitlines():
        f = line.split()
        fits[int(f[0]), int(f[1])].append(f)
    return fits


def consistent(row):
    value, expected = float.fromhex(row[9]), float.fromhex(row[10])
    return abs(value - expected) < 1e-9 and row[11] == "0" and row[12] == "0"


def recoveries(directory, variant, number):
    """Compare one user action straight after the first failed request."""
    old, new = (
        load(directory / f"wells-{number}-{n}.txt")
        for n in ("base", variant)
    )
    count = Counter()
    for key, before in old.items():
        after = new[key]
        if before[-1][2] != "recovery" or before[-2][12] == "0":
            continue
        a, b = before[-1], after[-1]
        assert a[:4] == b[:4]
        point, fit = (float.fromhex(before[-2][9]), float.fromhex(after[-2][9]))
        fa, fb = float.fromhex(a[10]), float.fromhex(b[10])
        assert point < fit or variant != "minos-retry-state"
        count["cases"] += 1
        count["old success, all free"] += a[4] == "1" and a[12] == "0"
        count["new success, all free"] += b[4] == "1" and b[12] == "0"
        count["old no higher than the discovered point"] += fa <= point + 1e-6
        count["new no higher than the discovered point"] += fb <= point + 1e-6
        count["new lower"] += fb < fa - 1e-3
        count["new higher"] += fb > fa + 1e-3
    print(["", "Minimize", "ReleaseVariable, Minimize", "GetMinosError"][number])
    for name, value in count.items():
        print(name, value, sep="\t")


def main(directory, variant):
    old, new = (
        load(directory / f"wells-0-{n}.txt") for n in ("base", variant)
    )
    assert old.keys() == new.keys()
    total = Counter()
    by_dim = defaultdict(Counter)
    for key, before in old.items():
        after = new[key]
        count = Counter(fits=1, valid=int(before[0][4]))
        first = next((i for i, (a, b) in enumerate(zip(before, after)) if a != b), None)
        assert len(before) == len(after)
        if first is not None:
            a, b = before[first], after[first]
            # The first difference must be a second discovery. That request must
            # return the same MINOS status and interval. Restoring the state also
            # keeps the coordinates and evaluation count, while refitting may not.
            assert a[2] in ("first", "second") and a[4] == "0" and int(a[6]) & 8
            assert a[:5] == b[:5] and a[6:9] == b[6:9]
            assert a[12] == "1" and b[12] == "0"
            if variant == "minos-retry-state":
                assert a[5] == b[5] and a[10] == b[10] and a[14] == b[14]
                assert a[16] == b[16]
            count["first change, refit invalid"] += int(b[5]) % 10 != 0
            count["first change, new minimum lower"] += float.fromhex(
                b[10]
            ) < float.fromhex(a[10]) - 1e-3
            count["changed fits"] += 1
        for a, b in zip(before, after):
            kind = a[2]
            assert a[:4] == b[:4]
            count[f"{kind} inconsistent old"] += not consistent(a)
            count[f"{kind} inconsistent new"] += not consistent(b)
            count[f"{kind} gained"] += a[4] == "0" and b[4] == "1"
            count[f"{kind} lost"] += a[4] == "1" and b[4] == "0"
            if kind == "refit":
                delta = float.fromhex(b[10]) - float.fromhex(a[10])
                count["refit lower"] += delta < -1e-3
                count["refit higher"] += delta > 1e-3
                count["refit old left a parameter fixed"] += a[12] != "0"
        count["calls old"] += int(before[-1][16])
        count["calls new"] += int(after[-1][16])
        total.update(count)
        by_dim[key[0]].update(count)
    names = list(total)
    print("quantity", *(f"n={d}" for d in by_dim), "all", sep="\t")
    for name in names:
        print(name, *(c[name] for c in by_dim.values()), total[name], sep="\t")
    for number in (1, 2, 3):
        recoveries(directory, variant, number)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    main(Path(sys.argv[1]), sys.argv[2])
