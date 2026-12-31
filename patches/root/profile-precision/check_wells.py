"""Score oblique wells against exact endpoints, the fitted level and a double fit."""

import argparse
import csv
from collections import Counter
from math import isfinite
from pathlib import Path

SEEDS = (949, 193, 257, 1049, 27183)
INPUTS = [
    "id",
    "strat",
    "off",
    "cost",
    "rate",
    "barrier",
    "skew",
    "slope",
    "bend",
    "unit",
    "theta",
    "weight",
    "radius",
    "start",
]


def score(before, after, oracle, n):
    counts = Counter()
    examples = []
    with before.open() as a, after.open() as b, oracle.open() as c:
        streams = (csv.DictReader(file, delimiter=" ") for file in (a, b, c))
        for index, (old, new, ref) in enumerate(zip(*streams, strict=True)):
            if (old["single"], new["single"], ref["single"]) != ("1", "1", "0"):
                raise ValueError(f"Wrong arithmetic in {after} at {index}")
            if str(index) != new["id"] or any(
                not old[k] == new[k] == ref[k] for k in INPUTS
            ):
                raise ValueError(f"Different input in {after} at {index}")
            counts["fits"] += 1
            counts["outer_changed"] += any(
                old[k] != new[k] for k in ("valid", "cov", "gap", "x0", "y0", "z0")
            )
            for k in ("lo", "hi"):
                ok = "valid_" + k
                if old[ok] == "1":
                    counts["lost"] += new[ok] != "1"
                    counts["changed_valid"] += new[ok] == "1" and new[k] != old[k]
                    continue
                if new[ok] != "1":
                    continue
                counts["new"] += 1
                y = float(new[k])
                truth = float(new["true_" + k])
                if truth != float(old["true_" + k]) or truth != float(ref["true_" + k]):
                    raise ValueError((index, k, truth))
                if not isfinite(y) or not isfinite(truth) or y == 0 or truth == 0:
                    raise ValueError((index, k, y))
                wrong = abs(y / truth - 1) > 0.03
                counts["global"] += wrong
                counts["fitted_level"] += abs(y / float(new["fit_" + k]) - 1) > 0.03
                if ref[ok] != "1":
                    counts["no_double"] += 1
                    continue
                value = float(ref[k])
                if not isfinite(value):
                    raise ValueError((index, k, value))
                counts["different_from_double"] += abs(y / value - 1) > 0.03
                if abs(value / truth - 1) <= 0.03:
                    counts["double_correct"] += 1
                    if wrong:
                        counts["new_wrong_with_correct_double"] += 1
                        if len(examples) < 3:
                            examples.append((index, k, y, value, truth))
    if counts["fits"] != n:
        raise ValueError((after, counts["fits"], n))
    if examples:
        print(after.name, "id, side, candidate, double, exact", examples)
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("variants", nargs="+")
    parser.add_argument(
        "--quick", action="store_true", help="Only use the first 30,000 draws"
    )
    args = parser.parse_args()
    for variant in args.variants:
        total = Counter()
        for seed in SEEDS[:1] if args.quick else SEEDS:
            files = [
                args.directory / f"{name}-{seed}.txt"
                for name in ("base", variant, "double")
            ]
            total.update(score(*files, 30000 if seed == 949 else 45000))
        print(variant, dict(total), flush=True)
