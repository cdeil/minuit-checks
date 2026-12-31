"""Compare the lossless minimum records and printed follow-up summaries together."""

import argparse
import csv
from collections import Counter
from pathlib import Path


def shards(folder, variant, action):
    return {
        path.name.removeprefix(variant + "-"): path
        for path in folder.glob(f"{variant}-*-{action}.tsv")
    }


def check_row(row, state, index):
    observed = (row["fit"], row["valid"], row["nfcn"], row["calls"])
    expected = (str(index), state[1], state[2], state[7])
    if observed != expected or state[0] != str(index):
        raise ValueError(f"Minimum record and summary disagree on row {index}")


def compare(before, after, fits):
    totals = Counter()
    with (
        before.open() as a,
        after.open() as b,
        before.with_suffix(".states").open() as c,
        after.with_suffix(".states").open() as d,
    ):
        rows = zip(
            csv.DictReader(a, delimiter="\t"),
            csv.DictReader(b, delimiter="\t"),
            c,
            d,
            strict=True,
        )
        for index, (old, new, left, right) in enumerate(rows):
            x = left.split()
            y = right.split()
            check_row(old, x, index)
            check_row(new, y, index)
            for key in ("kind", "npar", "offset"):
                if old[key] != new[key]:
                    raise ValueError(f"{key} differs for {before.name} on row {index}")
            totals["fits"] += 1
            totals["status_changes"] += x[6] != y[6]
            totals["minimum_changes"] += x != y
            totals["minimum_changes_beyond_covariance_status"] += (
                x[:6] != y[:6] or x[7:] != y[7:]
            )
            totals["summary_changes"] += old != new
            for flag in ("valid", "minos", "contour", "hesse"):
                totals[f"{flag}_lost"] += old[flag] == "1" and new[flag] != "1"
                totals[f"{flag}_gained"] += old[flag] != "1" and new[flag] == "1"
    if totals["fits"] != fits:
        raise ValueError(
            f"{before.name} compares {totals['fits']} rows, expected {fits}"
        )
    return totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("variants", nargs="+")
    parser.add_argument("--baseline", default="base")
    parser.add_argument("--action", choices=("only", "follow"), default="follow")
    parser.add_argument("--fits", type=int, default=12000)
    parser.add_argument("--shards", type=int)
    args = parser.parse_args()
    base = shards(args.folder, args.baseline, args.action)
    expected = (
        args.shards
        if args.shards is not None
        else (21 if args.action == "follow" else 18)
    )
    if len(base) != expected:
        raise ValueError(f"{len(base)} baseline files found, expected {expected}")
    for variant in args.variants:
        other = shards(args.folder, variant, args.action)
        if base.keys() != other.keys():
            missing = sorted(base.keys() - other.keys())
            extra = sorted(other.keys() - base.keys())
            raise ValueError(f"{variant}: missing {missing}, extra {extra}")
        counts = Counter()
        for suffix, before in sorted(base.items()):
            counts.update(compare(before, other[suffix], args.fits))
        print(variant, dict(counts))


if __name__ == "__main__":
    main()
