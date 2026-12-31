"""Compare identical cases, separately tracking status, accuracy and calls."""

import csv
import filecmp
import math
import sys
from pathlib import Path
from statistics import median

TOPICS = (
    "poisson-bin-volume",
    "poisson-bin-integral",
    "chi2-integral-volume",
    "pearson-derivatives",
    "combined",
)


def load(path):
    designs = {}
    fits = {}
    with path.open() as stream:
        for record in csv.reader(stream):
            tag, uid, *rest = record
            if tag == "D":
                if len(rest) != 14 or uid in designs:
                    raise ValueError(record)
                designs[uid] = tuple(map(float, rest))
            elif tag == "F":
                key = (uid, *rest[:3])
                if len(rest) != 12 or key in fits or uid not in designs:
                    raise ValueError(record)
                fits[key] = tuple(map(float, rest[3:]))
            else:
                raise ValueError(record)
    n = 360 if path.name == "integral.csv" else 2520
    if len(designs) != n or len(fits) != n * 12:
        raise ValueError(f"{path} has {len(designs)} designs and {len(fits)} fits")
    return designs, fits


def same(x, y):
    return len(x) == len(y) and all(
        a == b or (math.isnan(a) and math.isnan(b)) for a, b in zip(x, y)
    )


def valid(fit):
    return fit[:2] == (1, 1)


def good(fit, goal=1e-3):
    return valid(fit) and fit[2] > 0 and 0 <= fit[3] <= goal


def derivative(design, i):
    return abs(design[i] - design[10]) <= 1e-6 * (1 + abs(design[10]))


def report(label, before, after):
    x, ref = before
    y, current = after
    if (
        ref.keys() != current.keys()
        or x.keys() != y.keys()
        or any(x[k][:11] != y[k][:11] for k in x)
    ):
        raise ValueError("Different input data")

    def total(fits):
        print(
            len(fits),
            "valid",
            sum(map(valid, fits.values())),
            "pass",
            sum(map(good, fits.values())),
            "wrong >0.1 Up",
            sum(valid(f) and f[3] > 0.1 for f in fits.values()),
            "reported, model, grad",
            [int(sum(f[c] for f in fits.values())) for c in (4, 5, 6)],
        )

    print(label)
    total(ref)
    total(current)
    if label in ("all", "integrated Poisson, upper edge alone vs both corrections"):
        if not all(map(good, current.values())):
            raise ValueError(f"{label} fit failed")
        if not all(derivative(d, i) for d in y.values() for i in (11, 12, 13)):
            raise ValueError(f"{label} derivative mismatch")
        if any(f[5] < 1 or f[4] < 1 for f in current.values()):
            raise ValueError(f"{label} missing evaluation counts")
    for k in range(4):
        ids = {i for i in x if x[i][0] == k}
        if not ids:
            continue

        def deriv(dataset, ids=ids):
            return [sum(derivative(dataset[i], j) for i in ids) for j in (11, 12, 13)]

        print(
            "  objective",
            k,
            len(ids),
            "numeric, full, element",
            deriv(x),
            "->",
            deriv(y),
        )
        for method in ("Migrad", "Fumili"):
            keys = [key for key in ref if key[0] in ids and key[1] == method]
            a, b = [{j for j in keys if good(data[j])} for data in (ref, current)]

            def results(data, keys=keys):
                passed = sum(valid(data[j]) for j in keys)
                wrong = sum(valid(data[j]) and data[j][3] > 0.1 for j in keys)
                return passed, sum(good(data[j]) for j in keys), wrong

            def counts(data, keys=keys):
                return [int(sum(data[j][i] for j in keys)) for i in (4, 5, 6)]

            identical = sum(same(ref[j], current[j]) for j in keys)
            ratio = median(current[j][5] / ref[j][5] for j in a & b) if a & b else None
            print(
                "  ",
                method,
                len(keys),
                results(ref),
                "->",
                results(current),
                "gain/loss",
                len(b - a),
                len(a - b),
                "same",
                identical,
                "totals",
                counts(ref),
                counts(current),
                "paired model",
                ratio,
            )
            if a - b:
                j = max(
                    a - b,
                    key=lambda row: (
                        current[row][3] if math.isfinite(current[row][3]) else math.inf
                    ),
                )
                print("    worst loss", j, x[j[0]][:10], ref[j], "->", current[j])


def main(root):
    base = load(root / "base/main.csv")
    for topic in TOPICS:
        report(topic, base, load(root / topic / "main.csv"))
    for topic in ("bin-data-weights", "all"):
        if not filecmp.cmp(
            root / topic / "main.csv", root / topic / "shared.csv", shallow=False
        ):
            raise ValueError(f"{topic} copied and shared records differ")
        report(topic, base, load(root / topic / "main.csv"))
    integral = load(root / "poisson-bin-integral/integral.csv")
    # The unmodified pointwise gradient has no valid upper edge for integrated bins.
    report(
        "integrated Poisson, upper edge alone vs both corrections",
        integral,
        load(root / "combined/integral.csv"),
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
