"""Audit statuses, covariance, profile levels and counts using the C++ traces."""

import argparse
import math
from collections import Counter
from pathlib import Path


def state(directory, name, key):
    filename = directory / f"state-{name}.tsv"
    return [
        line.split()
        for line in filename.read_text().splitlines()
        if line.startswith(key + " ")
    ]


def check_state(directory):
    def pair(name, kind, expected, columns):
        base, topic = (state(directory, v, kind) for v in ("base", name))
        assert len(base) == len(topic) == expected
        result = list(zip(base, topic, strict=True))
        assert all(x[:columns] == y[:columns] for x, y in result)
        return result

    seeds = pair("seed-edm", "seed", 7, 3)
    assert all(
        float(y[3]) == 0 and int(y[4]) == math.isfinite(float(y[2])) for _, y in seeds
    )
    print("Seeds", len(seeds), "verified")

    goals = pair("edm-goal-info", "goal", 1500, 14)
    relative = []
    for _, row in goals:
        scale = 4 if int(row[1]) % 4 == 0 else 1
        limit, old, new = map(float, (row[9], row[14], row[15]))
        relative.extend([abs(old * scale * 10 / limit - 1), abs(new * 10 / limit - 1)])
    assert max(relative) < 1e-14
    print("Goal maximum relative discrepancy", max(relative))

    changes = Counter()
    for x, y in pair("hesse-goal", "goal", 1500, 5):
        assert x[7:14] == y[7:14]
        if x[5] == y[5]:
            continue
        positive = float(y[11]) > 0
        below = 0 <= float(y[10]) <= float(y[9])
        if y[5] == "0":
            changes["rejected"] += 1
            changes["rejected despite positive Hessian and small exact EDM"] += (
                positive and below
            )
        else:
            changes["accepted"] += 1
            changes["accepted with indefinite Hessian"] += not positive
    print("HESSE reclassification", dict(changes))

    for kind in ("hesse_min", "hesse_saved", "hesse_user"):
        pairs = pair("hesse-call-budget", kind, 120, 4 if kind == "hesse_user" else 5)

        def good(row, kind=kind):
            return (
                row[7] == "1"
                and row[8] == ("0" if kind == "hesse_min" else "3")
                and float(row[-1]) <= 1e-12
            )

        assert all(y[5] == y[6] for _, y in pairs)
        print(
            kind,
            "accurate old, new, lost, past budget among new accurate",
            sum(good(x) for x, _ in pairs),
            sum(good(y) for _, y in pairs),
            sum(good(x) and not good(y) for x, y in pairs),
            sum(good(y) and 0 < int(y[3]) < int(y[6]) for _, y in pairs),
        )

    for kind, variant, n, keys in (
        ("fixed", "fixed-limit-value", 18, 3),
        ("nan_calls", "nan-edm-calls", 9, 5),
        ("scan", "parameter-scan-calls", 15, 4),
    ):
        pairs = pair(variant, kind, n, keys)
        i, j = {"fixed": (5, 6), "nan_calls": (5, 7), "scan": (5, 6)}[kind]
        if kind == "scan":
            assert all(y[3] == y[4] and x[7] == y[7] for x, y in pairs)
        print(
            kind,
            "mismatches before and after",
            *(sum(x[i] != x[j] for x in group) for group in zip(*pairs)),
        )

    old = state(directory, "base", "minos")
    new = state(directory, "minos-covariance", "minos")
    assert len(old) == len(new) and len(old) >= 12
    assert all(a[:5] == b[:5] for a, b in zip(old, new, strict=True))
    assert [r for r in old if r[1] == "1"] == [r for r in new if r[1] == "1"]
    for rows in old, new:
        nuisance = [r for r in rows if r[1] != "1"]
        print(
            "Without a covariance, nuisance fits, observed calls, nonfinite coordinates",
            len(nuisance),
            sum(int(r[12]) for r in nuisance),
            sum(int(r[13]) for r in nuisance),
        )


def check_contours(directory):
    def rows(name):
        data = (directory / f"contours-{name}.tsv").read_text().splitlines()[1:]
        values = [line.split() for line in data]
        assert len(values) == 6000
        assert all(
            int(x[0]) == i and len(x) == 19 + int(x[11]) for i, x in enumerate(values)
        )
        return values

    def right(x):
        return (
            int(x[11]) >= int(x[9])
            and x[12] == "1"
            and 0 <= float(x[13]) < 0.001 * float(x[6])
            and x[16] == x[18] == "0"
        )

    old = rows("base")
    for topic in ["base", "contour-2d", "contour-border-calls", "both-counters"]:
        if (
            topic == "both-counters"
            and not (directory / "contours-both-counters.tsv").is_file()
        ):
            continue
        new = rows(topic)
        pairs = list(zip(old, new, strict=True))
        assert all(x[:11] == y[:11] for x, y in pairs)
        if topic in ("contour-border-calls", "both-counters"):
            assert all(x[:14] == y[:14] and x[15:] == y[15:] for x, y in pairs)
        print(
            topic,
            "accurate, lost, changed points, count mismatches",
            sum(map(right, new)),
            sum(right(x) and not right(y) for x, y in pairs),
            sum(x[19:] != y[19:] for x, y in pairs),
            sum(x[14] != x[15] for x in new),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    folder = parser.parse_args().directory
    check_state(folder)
    check_contours(folder)
