"""Score paired oblique-wells runs against the analytic profile and baseline double."""

import argparse
import csv
from collections import Counter
from pathlib import Path


def rows(path):
    with path.open() as stream:
        yield from csv.DictReader(stream, delimiter=" ")


def error(row, side):
    return abs(float(row[side]) / float(row["fit_" + side]) - 1)


def compare(baseline, candidate, reference):
    totals = Counter()
    failures = []
    for before, after, double in zip(
        rows(baseline), rows(candidate), rows(reference), strict=True
    ):
        assert before["id"] == after["id"] == double["id"]
        assert all(
            before[key] == after[key] for key in ("valid", "cov", "gap", "x0", "y0")
        )
        totals["fits"] += int(after["valid"])
        for side in ("lo", "hi"):
            key = "valid_" + side
            totals["valid_before"] += int(before[key])
            totals["valid_after"] += int(after[key])
            if before[key] == "1":
                if after[key] == "1":
                    totals["changed_valid"] += before[side] != after[side]
                else:
                    totals["lost"] += 1
                    totals["lost_accurate"] += error(before, side) <= 0.03
            elif after[key] == "1":
                totals["gained"] += 1
                miss = error(after, side)
                if miss > 0.03:
                    totals["new_inaccurate"] += 1
                    if double[key] == "1" and error(double, side) <= 0.03:
                        totals["new_inaccurate_accurate_double"] += 1
                        failures.append(
                            (
                                miss,
                                int(after["id"]),
                                side,
                                float(after[side]),
                                float(double[side]),
                            )
                        )
    for label, count in sorted(totals.items()):
        print(label, count)
    for miss, case, side, fit, oracle in sorted(failures, reverse=True)[:3]:
        print(
            f"case {case}, {side}, relative error {miss:.2%}, result {fit:.9g}, double {oracle:.9g}"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("baseline", "candidate", "reference"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    compare(args.baseline, args.candidate, args.reference)
