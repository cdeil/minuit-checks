"""Verify actual endpoint and contour levels and compare paired return statuses."""

import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

from oracle import Profile

CONTOUR_TARGET = -2 * math.log(0.32)
TOL = 0.03


def load(paths):
    groups = defaultdict(dict)
    for path in paths:
        with path.open() as stream:
            for line in stream:
                kind, seed, variant, *row = json.loads(line)
                if variant in groups[kind, seed]:
                    raise ValueError(f"Duplicate {(kind, seed, variant)} in {path}")
                groups[kind, seed][variant] = row
    return groups


def compare_recorded_raw(groups, path):
    seen = set()
    with path.open() as stream:
        for line in stream:
            kind, seed, parent, sides, points, calls = json.loads(line)
            key = kind, seed
            if key not in groups:
                continue
            trial, new_sides, new_points, new_calls, _ = groups[key]["raw"]
            if (trial, new_sides, new_points, sum(new_calls)) != (
                parent[:5],
                sides,
                points,
                calls,
            ):
                raise ValueError(f"The raw replay differs at {key}")
            if key in seen:
                raise ValueError(f"Duplicate reference record {key}")
            seen.add(key)
    if seen != groups.keys():
        raise ValueError(f"Reference trace is missing {len(groups) - len(seen)} rows")
    print(f"Raw confirms {len(seen)} reference records", flush=True)


def intervals(sides):
    return {
        key.removesuffix(".lower")
        for key in sides
        if key.endswith(".lower") and key.removesuffix(".lower") + ".upper" in sides
    }


def evaluate(oracle, row):
    parent, sides, points, _, _ = row
    if points and (points[0] != points[-1] or len(points) > 9):
        raise ValueError((oracle.kind, oracle.seed, points))
    side_checks = {}
    for name, shift in sides.items():
        par, side = name.split(".")
        idx = oracle.names.index(par)
        coordinate = parent[3][idx] + shift
        level = oracle.delta((idx,), (coordinate,))
        direction = 1 if side == "upper" else -1
        right_side = direction * (coordinate - oracle.center[idx]) > 0
        side_checks[name] = (level, coordinate, right_side)
    contour = [(oracle.delta((0, 1), pt) / CONTOUR_TARGET, pt) for pt in points[:-1]]
    complete = len(points) == 9 and len(set(map(tuple, points[:-1]))) == 8
    return side_checks, contour, complete


class Summary:
    def __init__(self):
        self.count = Counter()
        self.magnitude = []
        self.worst = {}
        self.bad_examples = []
        self.parent_examples = []

    def extent(self, measure, error, *record):
        if measure not in self.worst or error > self.worst[measure][0]:
            self.worst[measure] = (error, *record)

    def add(self, oracle, row, evaluated, original):
        parent, sides, points, (fit, minos, contour_calls), new_minima = row
        seed = oracle.seed
        c = self.count
        c["datasets"] += 1
        if parent[0]:
            gap = (oracle.value(parent[3]) - oracle.fmin) / oracle.up
            self.extent("parent_gap", gap, seed, parent[3])
            c["parents"] += 1
            c["fit_calls"] += fit
            c["minos_calls"] += minos
            c["contour_calls"] += contour_calls
            c["new_minimum_flags"] += len(new_minima)
            self.magnitude.append(abs(parent[1]))
        else:
            c["failed_fit_calls"] += fit
            if len(self.parent_examples) < 10:
                self.parent_examples.append(seed)
        side_checks, contour, complete = evaluated
        goods = set()
        for name, (level, point, right_side) in side_checks.items():
            error = abs(level - 1)
            self.extent("side", error, seed, name, point, level)
            if right_side and error <= TOL:
                goods.add(name)
            elif len(self.bad_examples) < 10:
                self.bad_examples.append((seed, name, point, level))
        c["sides"] += len(sides)
        c["good_sides"] += len(goods)
        c["intervals"] += len(intervals(sides))
        c["good_intervals"] += len(intervals(goods))
        c["contours"] += complete
        c["partial_contours"] += bool(points) and not complete
        good_contour = complete
        for level, point in contour:
            error = abs(level - 1)
            measure = "vertex" if complete else "partial_vertex"
            self.extent(measure, error, seed, point, level)
            c[measure + "_misses"] += error > TOL
            good_contour &= error <= TOL
            if error > TOL and len(self.bad_examples) < 10:
                self.bad_examples.append((seed, measure, point, level))
        c["good_contours"] += good_contour
        self.pair(original, set(sides), goods, complete, good_contour)

    def pair(self, original, sides, goods, complete, good_contour):
        checks, points, completed = original
        raw_good = {
            name
            for name, (level, _, right_side) in checks.items()
            if right_side and abs(level - 1) <= TOL
        }
        raw_good_contour = completed and all(
            abs(level - 1) <= TOL for level, _ in points
        )
        c = self.count
        c["gained_sides"] += len(sides - checks.keys())
        c["lost_sides"] += len(checks.keys() - sides)
        c["gained_good_sides"] += len(goods - raw_good)
        c["lost_good_sides"] += len(raw_good - goods)
        c["gained_intervals"] += len(intervals(sides) - intervals(checks))
        c["lost_intervals"] += len(intervals(checks) - intervals(sides))
        c["gained_contours"] += complete and not completed
        c["lost_contours"] += completed and not complete
        c["gained_good_contours"] += good_contour and not raw_good_contour
        c["lost_good_contours"] += raw_good_contour and not good_contour

    def report(self):
        return dict(self.count) | {
            "median_abs_fmin": median(self.magnitude),
            "worst": self.worst,
            "first_misses": self.bad_examples,
            "first_failed_parents": self.parent_examples,
        }


def score(groups):
    summaries = defaultdict(Summary)
    for (kind, seed), rows in groups.items():
        oracle = Profile(kind, seed)
        raw = evaluate(oracle, rows["raw"])
        for variant, row in rows.items():
            result = raw if variant == "raw" else evaluate(oracle, row)
            summaries[kind, variant].add(oracle, row, result, raw)
    for key, summary in summaries.items():
        print(json.dumps([*key, summary.report()], allow_nan=False), flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("paths", nargs="+", type=Path)
    cli.add_argument("--recorded-raw", type=Path)
    args = cli.parse_args()
    groups = load(args.paths)
    if not groups:
        cli.error("No replay rows")
    if args.recorded_raw:
        compare_recorded_raw(groups, args.recorded_raw)
    score(groups)
