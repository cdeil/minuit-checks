"""Pair complete hexadecimal fit states and tabular metrics by generated problem."""

import argparse
import csv
from collections import Counter

from sample_grid import sample, shards


def delta(before, after, fits, quick=False, detail=False):
    total = Counter()
    for shard in shards(False, quick):
        path, other = (sample(name, shard, False) for name in (before, after))
        c = Counter()
        with (
            path.with_suffix(".states").open() as a,
            other.with_suffix(".states").open() as b,
            path.open() as f,
            other.open() as g,
        ):
            pairs = zip(
                a,
                b,
                csv.DictReader(f, delimiter="\t"),
                csv.DictReader(g, delimiter="\t"),
                strict=True,
            )
            for index, (line, updated, x, y) in enumerate(pairs):
                i, valid, *_ = line.split()
                j, ok, *_ = updated.split()
                if not (
                    str(index) == i == j == x["fit"] == y["fit"]
                    and valid == x["valid"]
                    and ok == y["valid"]
                    and all(x[key] == y[key] for key in ("kind", "offset", "npar"))
                ):
                    raise ValueError(f"{path} and {other} inconsistent at {index}")
                c["total"] += 1
                if valid == "1":
                    c["valid"] += 1
                    c["valid_changed"] += line != updated
                    c["lost"] += ok != "1"
                elif ok == "1":
                    c["added"] += 1
                    c["pull_above_half"] += not (float(y["pull"]) <= 0.5)
                c["changed"] += line != updated
        if c["total"] != fits:
            raise ValueError(f"{path} contains {c['total']} fits, expected {fits}")
        total.update(c)
        if detail:
            print(path.name, dict(c))
    return total


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base")
    parser.add_argument("branches", nargs="+")
    parser.add_argument("--fits", type=int, default=12000)
    parser.add_argument("--detail", action="store_true")
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args()
    if args.fits < 1:
        parser.error("Use a positive sample size")
    for branch in args.branches:
        print(
            branch,
            dict(delta(args.base, branch, args.fits, args.quick, args.detail)),
            flush=True,
        )
