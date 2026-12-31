"""Summarize probe rows written by study.py."""

import csv
import gzip
import os
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

HERE = Path(
    os.environ.get(
        "GRADIENT_RESULTS",
        Path(os.environ.get("MINUIT_CHECKS_DATA", Path.home() / "data/minuit-checks"))
        / "tasks/gradients",
    )
)
raw = HERE / "results.csv"
with raw.open() if raw.is_file() else gzip.open(HERE / "results.csv.gz", "rt") as f:
    rows = list(csv.DictReader(f))


def groups(candidates, keys):
    grouped = defaultdict(list)
    for row in candidates:
        grouped[tuple(row[k] for k in keys)].append(row)
    return sorted(grouped.items())


def table(candidates, keys, state="state"):
    print(
        " | ".join(keys),
        "| N | mismatch | agreement | unresolved | unchanged | FCN p50/max",
    )
    for key, instances in groups(candidates, keys):
        counts = Counter(row[state] for row in instances)
        n = len(instances)
        calls = [int(row["nfcn"]) for row in instances]
        print(
            " | ".join(key),
            f"| {n} | {counts['mismatch']} | {counts['agreement']} | {counts['unresolved']} | "
            f"{sum(row['unchanged'] == 'True' for row in instances)} | {median(calls):g}/{max(calls)}",
        )


suite = [r for r in rows if r["case"].startswith(("classic/", "bounded/"))]
normal = [r for r in suite if r["method"] == "normal" and r["directions"] == "2"]
print("Two normal directions, benchmark cases")
table(normal, ("mutation", "point"))
print("\nOne through four normal directions at starts")
table(
    [r for r in suite if r["method"] == "normal" and r["point"] == "start"],
    ("mutation", "directions"),
)
print("\nNormal correct gradients using coarse-only relative comparison")
table([r for r in normal if r["mutation"] == "correct"], ("point",), "naive")
print("\nTwo normals with a single stencil and the FCN magnitude roundoff allowance")
table([r for r in normal if r["mutation"] == "correct"], ("point",), "one_scale")
print("\nTwo normals at both h and 16h, with a matching discrepancy sign")
for key, instances in groups(normal, ("mutation", "point")):
    flagged = sum(r["state"] == "mismatch" for r in instances)
    confirmed = sum(r["confirmed"] == "True" for r in instances)
    print(*key, flagged, confirmed)
print("\nTwo normals, strong and weak mutations at starts by dimension")
table(
    [
        r
        for r in normal
        if r["point"] == "start" and r["mutation"] in ("permute", "one-half", "bias")
    ],
    ("n", "mutation"),
)
print("\nChanged gradients missed on more than one seed at starts, two normals")
missed = Counter(
    (r["case"], r["mutation"], r["state"])
    for r in normal
    if r["point"] == "start"
    and r["state"] != "mismatch"
    and r["mutation"] != "correct"
    and r["unchanged"] == "False"
)
for missed_case, count in missed.most_common():
    if count > 1:
        print(missed_case, count)
print("\nCorrect gradient flagged using any seeded normal pair")
for case, point in sorted(
    {
        (r["case"], r["point"])
        for r in normal
        if r["mutation"] == "correct" and r["state"] == "mismatch"
    }
):
    print(case, point)
print("\nControlled quadratic, two normal directions")
quadratic = [
    r
    for r in rows
    if r["case"].startswith("controlled/quadratic/")
    and r["method"] == "normal"
    and r["directions"] == "2"
]
for row in quadratic:
    row["offset"] = row["case"].split("-offset")[1].split("-")[0]
table(
    [
        r
        for r in quadratic
        if r["mutation"]
        in ("correct", "factor2", "one-half", "omit-chain", "fixed-only")
    ],
    ("dtype", "offset", "mutation", "point"),
)
print("\nControlled cancellation directions")
cancellation = [
    r
    for r in rows
    if "directional-cancellation" in r["case"] and r["mutation"] == "equal-and-opposite"
]
table(cancellation, ("case", "method", "directions"))
print("\nPrecision stress cases, normal, two directions")
for r in rows:
    if (
        ("quantized" in r["case"] or "cancelled-fcn" in r["case"])
        and r["method"] == "normal"
        and r["directions"] == "2"
        and r["mutation"] == "correct"
    ):
        print(r["case"], r["seed"], r["state"], r["known_noise"], r["max_tolerance"])
print("\nDimensional axis sweep cost")
table(
    [
        r
        for r in suite
        if r["point"] == "start"
        and r["method"] == "axis"
        and r["n"] == "100"
        and r["mutation"] in ("correct", "one-half", "bias")
    ],
    ("mutation",),
)
