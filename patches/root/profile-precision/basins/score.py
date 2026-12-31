"""Score Poisson endpoints and categorize the paired exact-well comparisons."""

import argparse
import csv
import json
from collections import Counter
from functools import lru_cache
from pathlib import Path

from check_levels import conditional
from conditionals import NAMES

profile = lru_cache(None)(conditional)


def local(path):
    fit = sides = intervals = calls = bad_level = bad_bracket = 0
    worst = 0.0
    for seed, row in map(json.loads, path.open()):
        fit += row["valid"]
        calls += row["parent_calls"] + row["profile_calls"]
        for a, b in zip(row["sides"][::2], row["sides"][1::2], strict=True):
            intervals += a[2] and b[2]
        for name, direction, valid, endpoint, *_ in row["sides"]:
            if not valid:
                continue
            sides += 1
            check = profile("poisson", seed)
            level = abs(check(NAMES[name], endpoint) - 1)
            margin = 0.03 * direction * abs(endpoint - row["center"][name])
            bad_bracket += (
                not check(NAMES[name], endpoint - margin)
                < 1
                < check(NAMES[name], endpoint + margin)
            )
            bad_level += level > 0.03
            worst = max(worst, level)
    print(
        path,
        {
            "fits": fit,
            "sides": sides,
            "intervals": intervals,
            "calls": calls,
            "worst_level_error": worst,
            "level_errors_above_3pct": bad_level,
            "missed_brackets": bad_bracket,
        },
    )


def linux(directory):
    def load(name):
        return {
            row[1]: row for row in map(json.loads, (directory / f"{name}.jsonl").open())
        }

    releases = load("release642")
    for variant in ("guarded", "two-starts"):
        found = Counter()
        worst = 0.0
        for seed, entry in load(variant).items():
            reference = releases[seed]
            old = reference[3]
            sides = entry[3]
            found["gained"] += len(sides.keys() - old.keys())
            for side in sorted(old.keys() - sides.keys()):
                parameter = side.split(".")[0]
                delta = old[side]
                x = reference[2][3][NAMES.index(parameter)] + delta
                probe = profile("poisson", seed)
                level = probe(parameter, x)
                inside = probe(parameter, x - 0.03 * delta)
                outside = probe(parameter, x + 0.03 * delta)
                found["lost"] += 1
                found["verified_level_within_3pct"] += abs(level - 1) < 0.03
                found["valid_3pct_bracket"] += inside < 1 < outside
                worst = max(worst, abs(level - 1))
                print(variant, seed, side, level, inside < 1 < outside)
        print(variant, dict(found), "worst release-only level error", worst)


def wells(directory):
    for variant in ("guarded", "two-starts"):
        classes = Counter()
        for seed in (949, 193, 257, 1049, 27183):
            old = directory / f"base-{seed}.txt"
            new = directory / f"{variant}-{seed}.txt"
            reference = directory / f"double-{seed}.txt"
            with old.open() as a, new.open() as b, reference.open() as c:
                readers = [csv.DictReader(file, delimiter=" ") for file in (a, b, c)]
                for base, trial, double in zip(*readers, strict=True):
                    if not base["id"] == trial["id"] == double["id"]:
                        raise ValueError(f"Unpaired rows in seed {seed}")
                    for side in ("lo", "hi"):
                        flag = f"valid_{side}"
                        if (base[flag], trial[flag]) != ("0", "1"):
                            continue
                        exact = float(trial[f"true_{side}"])
                        candidate = float(trial[side])
                        trial_correct = abs(candidate / exact - 1) <= 0.03
                        if double[flag] != "1":
                            classes[trial_correct, "double invalid"] += 1
                            continue
                        other = float(double[side])
                        double_correct = abs(other / exact - 1) <= 0.03
                        differs = abs(candidate / other - 1) > 0.03
                        classes[trial_correct, double_correct, differs] += 1
        print(
            variant,
            "(candidate correct, double correct, differs from double)",
            dict(classes),
        )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("local", nargs="*", type=Path)
    cli.add_argument("--linux-seeds", type=Path)
    cli.add_argument("--well-scores", type=Path)
    args = cli.parse_args()
    for file in args.local:
        local(file)
    if args.linux_seeds:
        linux(args.linux_seeds)
    if args.well_scores:
        wells(args.well_scores)
