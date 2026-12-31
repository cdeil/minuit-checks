"""Compare complete and individual MINOS results with exact and double profiles."""

import csv
import sys
from collections import Counter
from pathlib import Path


def load(path):
    with open(path) as file:
        for record in csv.DictReader(file, delimiter=" "):
            yield {key: float(value) for key, value in record.items()}


def error(record, side, level="true"):
    xx, exact = record[side], record[f"{level}_{side}"]
    relative = abs((xx - exact) / exact)
    if level == "true":
        relative = max(relative, abs(record[f"level_{side}"] - 1.0))
    return relative


def compare(baseline, candidate, precise):
    count = Counter()
    worst = (0.0,)
    incorrect = []
    for old, new, double in zip(
        load(baseline), load(candidate), load(precise), strict=True
    ):
        assert old["id"] == new["id"] == double["id"]
        assert old["single"] == new["single"] == 1 and double["single"] == 0
        count["cases"] += 1
        for key in ("valid", "cov", "gap", "x0", "y0"):
            assert old[key] == new[key], (old["id"], key, old[key], new[key])
        count["valid parents"] += bool(old["valid"])
        for label, record in (("base", old), ("candidate", new), ("double", double)):
            count[label, "calls"] += int(record["calls"])
            count[label, "nonfinite"] += int(record["nonfinite"])
            count[label, "mismatched counts"] += record["calls"] != record["counted"]
            count[label, "intervals"] += bool(record["valid_lo"] and record["valid_hi"])
        for side in ("lo", "hi"):
            old_valid = bool(old[f"valid_{side}"])
            new_valid = bool(new[f"valid_{side}"])
            double_correct = (
                bool(double[f"valid_{side}"]) and error(double, side) <= 0.03
            )
            count["double correct sides"] += double_correct
            count["baseline valid sides"] += old_valid
            count["candidate valid sides"] += new_valid
            count["old wrong"] += old_valid and error(old, side) > 0.03
            count["old wrong with correct double"] += (
                old_valid and error(old, side) > 0.03 and double_correct
            )
            if old_valid:
                count["lost"] += not new_valid
                count["changed"] += new_valid and new[side] != old[side]
            if new_valid and not old_valid:
                count["added"] += 1
                added = error(new, side)
                count["new wrong"] += added > 0.03
                count["new wrong with correct double"] += (
                    added > 0.03 and double_correct
                )
                count["new >3% coordinate wrt fitted level"] += (
                    error(new, side, "fit") > 0.03
                )
                item = (
                    added,
                    int(new["id"]),
                    side,
                    new[side],
                    new[f"true_{side}"],
                    new[f"level_{side}"],
                    double_correct,
                    new["gap"],
                )
                worst = max(worst, item)
                if added > 0.03:
                    incorrect.append(item)
    print(dict(count))
    print("worst", worst)
    for row in sorted(incorrect, reverse=True)[:10]:
        print(row)


if __name__ == "__main__":
    compare(*map(Path, sys.argv[1:]))
