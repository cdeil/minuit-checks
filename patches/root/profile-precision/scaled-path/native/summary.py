"""Report parent, MINOS, contour and covariance outcomes against unmodified ROOT."""

import json
import sys
from collections import Counter
from pathlib import Path


def load(path):
    with path.open() as stream:
        return json.load(stream)


def outcomes(path):
    sample = {}
    counts = Counter()
    with path.open() as data:
        for kind, seed, single, parent, profiles, contour, calls, *_ in map(
            json.loads, data
        ):
            if not single:
                continue
            key = kind, seed
            if key in sample:
                raise ValueError(f"duplicate result {key}")
            sides = {
                (i, j)
                for i, *pair, _ in profiles
                for j, side in enumerate(pair)
                if side[0]
            }
            sample[key] = (parent[0], sides, len(contour) == 8)
            counts["parents"] += parent[0]
            counts["sides"] += len(sides)
            counts["intervals"] += sum(
                bool(lo[0] and hi[0]) for i, lo, hi, _ in profiles
            )
            counts["contours"] += len(contour) == 8
            for stage, evaluations in (
                ("parent", [parent[-1]]),
                ("minos", [row[-1] for row in profiles]),
                ("contour", [calls]),
            ):
                for actual, ngrad, nonfinite, gradbad, reported in evaluations:
                    assert not ngrad and not gradbad
                    counts["calls"] += actual
                    counts[stage] += actual
                    counts["mismatches"] += reported != actual
                    counts["nonfinite"] += nonfinite
    if len(sample) != 6000:
        raise ValueError(f"expected 6000 results in {path}")
    return sample, counts


def table(base, trial, stats):
    a, summary = trial
    assert a.keys() == base.keys()
    for key in a:
        x, s, w = base[key]
        y, t, v = a[key]
        summary["gains"] += y and not x
        summary["losses"] += x and not y
        summary["lost_sides"] += len(s - t)
        summary["lost_contours"] += w and not v
    totals = Counter()
    for row in stats["counts"].values():
        totals.update(row)
    for k, m in (
        ("valid parents", "parents"),
        ("intervals", "intervals"),
        ("complete contours", "contours"),
        ("sides", "sides"),
        ("parent FCN", "parent"),
        ("contour FCN", "contour"),
        ("MINOS FCN", "minos"),
    ):
        assert totals[k] == summary[m], (k, totals[k], summary[m])
    for key in (
        "signed independent",
        "signed relative to paired double",
        "contour level",
        "profile level",
        "endpoint independent",
        "covariance relative eigenvalue",
    ):
        summary[key] = totals[key + " >3%"]
    summary["missing double"] = totals["missing paired double sides"]
    summary["winding"] = totals["bad contour winding"]
    return summary


def report(source):
    d = source / "native"
    for first in (0, 2000):
        section = source / "holdout" if first else source
        reference, cost = outcomes(section / "scores/likelihood-base.jsonl")
        print(first, "unmodified", dict(cost))
        tag = "holdout" if first else "2000"
        for name in (
            "native-cube",
            "native-fixed",
            "native-resolved",
            "native-bounded",
            "restart-simple",
            "restart-rich",
            "restart-hesse",
            "restart-hessewide",
            "restart-marginal",
            "restart-marginalwide",
        ):
            if first and name in ("native-cube", "native-fixed"):
                continue
            suffix = "-holdout-score" if first else "-score"
            fast = load(d / f"{name}{suffix}.json")
            data = outcomes(d / f"{name}-{tag}.jsonl")
            summary = table(reference, data, fast)
            print(first, name, json.dumps(summary, sort_keys=True))
            if name == "restart-hessewide":
                exact = load(d / f"{name}-{tag}-roots.json")
                assert exact["counts"] == fast["counts"]
                print(
                    first,
                    "maxima",
                    {
                        k: max(row[k][0] for row in exact["worst"].values())
                        for k in exact["worst"]["poisson"]
                    },
                )
        for name in ("native-resolved", "restart-simple", "restart-hessewide"):
            stats = load(d / f"{name}-control-score.json")
            if not first:
                print(
                    name,
                    "control",
                    dict(sum((Counter(row) for row in stats.values()), Counter())),
                )
    print("hidden", load(d / "hidden-score.json"))


if __name__ == "__main__":
    report(Path(sys.argv[1]))
