#!/usr/bin/env python3
"""Compare the two warped-contour runs and any optional extra variant."""

import argparse
from pathlib import Path


def read_rows(path):
    with path.open() as stream:
        header = next(stream).split()
        rows = {}
        for line in stream:
            fields = line.split(maxsplit=len(header) - 1)
            row = dict(zip(header, fields))
            for key in (
                "id",
                "request",
                "strategy",
                "fit",
                "size",
                "minos_x",
                "minos_y",
                "reported",
                "actual",
                "above",
                "below",
                "nonfinite",
            ):
                row[key] = int(row[key])
            for key in ("up", "min", "worst"):
                row[key] = float(row[key])
            if row["id"] in rows or len(row.get("points", "").split()) != row["size"]:
                raise ValueError(
                    f"{path}: repeated id or incomplete points in case {row['id']}"
                )
            rows[row["id"]] = row
    if not rows:
        raise ValueError(f"Empty report {path}")
    return rows


def complete(row):
    return row["size"] == row["request"]


def tally(reference, run):
    ids = list(reference)
    good_fits = [
        i
        for i in ids
        if reference[i]["fit"] and reference[i]["min"] / reference[i]["up"] < 1e-4
    ]
    same_inputs = (
        "family",
        "amplitude",
        "center",
        "width",
        "tilt",
        "spread",
        "up",
        "x0",
        "y0",
        "request",
        "strategy",
        "fit",
        "min",
    )
    if any(reference[i][key] != run[i][key] for i in ids for key in same_inputs):
        raise ValueError("the runs have different inputs or initial fits")

    rows = [run[i] for i in good_fits]
    count_full = sum(complete(row) for row in rows)
    count_accurate = sum(complete(row) and row["worst"] <= 0.01 for row in rows)
    count_empty = sum(row["size"] == 0 for row in rows)
    count_points = sum(row["size"] for row in rows)
    above, below, nonfinite = (
        sum(row[key] for row in rows) for key in ("above", "below", "nonfinite")
    )
    calls = sum(row["actual"] for row in rows)
    call_mismatches = sum(row["actual"] != row["reported"] for row in rows)
    losses = [i for i in good_fits if complete(reference[i]) and not complete(run[i])]
    gains = [i for i in good_fits if not complete(reference[i]) and complete(run[i])]
    common_full = [i for i in good_fits if complete(reference[i]) and complete(run[i])]
    worse_above = [i for i in common_full if run[i]["above"] > reference[i]["above"]]
    worse_below = [i for i in common_full if run[i]["below"] > reference[i]["below"]]
    worse_worst = [
        i for i in common_full if run[i]["worst"] - reference[i]["worst"] > 0.005
    ]
    calls_only = [
        i
        for i in good_fits
        if run[i].get("points") == reference[i].get("points")
        and run[i]["actual"] > reference[i]["actual"]
    ]
    print(
        f"Qualified fits {len(rows)}, complete contours {count_full}, "
        f"complete within 1% {count_accurate}, empty contours {count_empty}"
    )
    print(
        f"Returned points {count_points}, >1% above {above}, >1% below {below}, "
        f"nonfinite {nonfinite}"
    )
    print(f"Observed calls {calls}, call-count mismatches {call_mismatches}")
    print(f"Lost complete {len(losses)} {losses}, gained complete {len(gains)}")
    print(f"More above points among complete pairs {worse_above}")
    print(f"More below points among complete pairs {worse_below}")
    print(
        f"Worst error increased by >0.5 percentage points among complete pairs {worse_worst}"
    )
    print(f"Identical output points with additional calls {calls_only}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("variants", type=Path, nargs="+")
    parser.add_argument("--cases", nargs="+", type=int, default=[])
    args = parser.parse_args()
    base = read_rows(args.baseline)
    for path in [args.baseline, *args.variants]:
        candidate = read_rows(path)
        if candidate.keys() != base.keys():
            raise ValueError("the runs have different case IDs")
        print(path.name)
        tally(base, candidate)
        for i in args.cases:
            row = candidate[i]
            worst = f"{100 * row['worst']:.6g}%" if row["size"] else "-"
            print(
                f"Case {i}: {row['size']}/{row['request']}, worst {worst}, "
                f"calls {row['actual']}, MINOS {row['minos_x']}/{row['minos_y']}"
            )


if __name__ == "__main__":
    main()
