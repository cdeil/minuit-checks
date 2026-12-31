"""Pair outputs of measure.py --follow and assess MINOS against the offset-free fit."""

import argparse
import csv
from collections import Counter

from sample_grid import sample, shards


def compare(source, target, oracle, count=None):
    counts, maxima = Counter(), Counter()
    fields = ("valid", "minos", "contour", "hesse")

    def badness(row, ref):
        if row["minos"] != "1" or ref["minos"] != "1":
            return None
        return max(
            abs(
                (float(row[k]) + float(row["value0"]))
                / (float(ref[k]) + float(ref["value0"]))
                - 1
            )
            for k in ("lower", "upper")
        )

    def level(row):
        if row["contour"] == "1" and row["npar"] == "2":
            return max(abs(float(p) - 1) for p in row["contour_points"].split(","))

    with source.open() as a, target.open() as b, oracle.open() as c:
        for i, (x, y, z) in enumerate(
            zip(*(csv.DictReader(f, delimiter="\t") for f in (a, b, c)), strict=True)
        ):
            if count is not None and i == count:
                break
            if (
                not str(i) == x["fit"] == y["fit"] == z["fit"]
                or x["offset"] != y["offset"]
                or any(x[key] != y[key] or x[key] != z[key] for key in ("kind", "npar"))
            ):
                raise ValueError(f"{source} and {target} inconsistent at {i}")
            counts["fits"] += 1
            counts["changed"] += x != y
            counts["allcalls"] += int(y["allcalls"]) - int(x["allcalls"])
            for k in fields:
                orig, new = x[k] == "1", y[k] == "1"
                counts[k] += new
                if orig and not new:
                    counts[k + "_lost"] += 1
                if new and not orig:
                    counts[k + "_gain"] += 1
            if y["valid"] == "1" and x["valid"] != "1":
                maxima["added_fit_gap"] = max(
                    maxima["added_fit_gap"], float(y["above_min"])
                )
                maxima["added_fit_pull"] = max(
                    maxima["added_fit_pull"], float(y["pull"])
                )
            if y["minos"] == "1":
                n = badness(y, z)
                old = badness(x, z)
                if n is None:
                    counts["no_minos_reference"] += 1
                else:
                    maxima["endpoint"] = max(maxima["endpoint"], n)
                    if old is None:
                        maxima["added_endpoint"] = max(maxima["added_endpoint"], n)
                    if n > 0.03 and (old is None or old <= 0.03):
                        counts["new_minos_miss"] += 1
            new_level, old_level = level(y), level(x)
            if new_level is not None:
                maxima["level"] = max(maxima["level"], new_level)
                if old_level is None:
                    maxima["added_level"] = max(maxima["added_level"], new_level)
                if new_level > 0.03 and (old_level is None or old_level <= 0.03):
                    counts["new_contour_miss"] += 1
    if not counts["fits"] or (count and counts["fits"] != count):
        raise ValueError(f"Unexpected sample size {counts['fits']} in {source}")
    return counts, maxima


def summary(branch, base, count, detail, fits=12000, quick=False):
    totals, worst = Counter(), Counter()
    for shard in shards(True, quick):
        _, strategy = shard
        path, other = (sample(name, shard, True) for name in (base, branch))
        oracle = sample(base, (("zero", "0", 4), strategy), True)
        counts, maxima = compare(path, other, oracle, count)
        if counts["fits"] != (count or fits):
            raise ValueError(f"Unexpected sample size {counts['fits']} in {path}")
        if detail:
            print(branch, path.name, dict(counts), dict(maxima))
        totals.update(counts)
        worst |= maxima
    print(branch, "all", dict(totals), dict(worst))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("branches", nargs="+")
    parser.add_argument("--base", default="base")
    parser.add_argument("--first", type=int)
    parser.add_argument("--detail", action="store_true")
    parser.add_argument("--fits", type=int, default=12000)
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args()
    if args.fits < 1 or (args.first is not None and not 1 <= args.first <= args.fits):
        parser.error("Use a positive sample size and a valid prefix")

    for branch in args.branches:
        summary(branch, args.base, args.first, args.detail, args.fits, args.quick)
