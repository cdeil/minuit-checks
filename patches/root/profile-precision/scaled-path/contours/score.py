"""Compare paired contour replays and score each vertex with an external double profile."""

import argparse
import json
import math
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.append(str(Path(os.environ["MINUIT_SCALED_PATH"])))
from likeness import Profile

TARGET = -2.0 * math.log(0.32)


def read(path):
    with open(path) as file:
        return {tuple(row[:3]): row[3:] for row in map(json.loads, file)}


def geometry(vertices, center):
    xy = np.array(vertices)
    if (
        not len(vertices)
        or not np.isfinite(xy).all()
        or len(set(map(tuple, xy))) < len(xy)
    ):
        return False
    rays = xy - center
    following = np.roll(rays, -1, axis=0)
    cross = rays[:, 0] * following[:, 1] - rays[:, 1] * following[:, 0]
    dot = (rays * following).sum(axis=1)
    increments = np.arctan2(cross, dot)
    return bool(
        (increments > 0).all() and abs(increments.sum() - 2.0 * math.pi) < 1.0e-10
    )


def compare(baseline, candidate, npoints=8, pair=(0, 1)):
    old = read(baseline)
    new = read(candidate)
    if old.keys() != new.keys():
        raise ValueError(f"{baseline} and {candidate} have different keys")
    stats = defaultdict(Counter)
    details = {}
    for key in old:
        kind, seed, single = key
        a, b = old[key], new[key]
        summary = stats[kind, single]
        summary["records"] += 1
        summary["record changes"] += a != b
        summary["parent changes"] += a[0] != b[0]
        if not a[0][0]:
            continue
        summary["valid parents"] += 1
        va, vb = a[2], b[2]
        complete_a, complete_b = len(va) == npoints, len(vb) == npoints
        for label, row, complete in (
            ("before", a, complete_a),
            ("after", b, complete_b),
        ):
            c = row[3]
            summary[label + " calls"] += c[0]
            summary[label + " gradients"] += c[1]
            summary[label + " nonfinite inputs"] += c[2]
            summary[label + " calls in incomplete"] += c[0] * (not complete)
            summary[label + " count mismatch"] += c[0] != c[-1]
            summary[label + " count difference"] += c[0] - c[-1]
            summary[label + " vertices " + str(len(row[2]))] += 1
        if single and (not complete_a or va != vb) and complete_b:
            summary["new complete"] += not complete_a
        summary["lost complete"] += complete_a and not complete_b
        summary["changed complete"] += complete_a and complete_b and va != vb
        summary["worse partial"] += len(vb) < len(va)
        summary["partial records losing coordinates"] += bool(
            va and not complete_a and set(map(tuple, va)) - set(map(tuple, vb))
        )
        summary["paired call delta maximum"] = max(
            summary["paired call delta maximum"], b[3][0] - a[3][0]
        )
        score = single and (va != vb or complete_b)
        if not score or not vb:
            continue
        oracle = Profile(kind, seed)
        gaps = [oracle.gap({pair[0]: x, pair[1]: y}) / TARGET for x, y in vb]
        errors = [abs(gap - 1.0) for gap in gaps]
        summary["after max vertex error"] = max(
            summary["after max vertex error"], max(errors)
        )
        if complete_b:
            summary["after invalid winding"] += not geometry(
                vb, oracle.center[list(pair)]
            )
            summary["after complete max vertex error"] = max(
                summary["after complete max vertex error"], max(errors)
            )
            summary["after complete vertices outside 3%"] += sum(
                error > 0.03 for error in errors
            )
        elif va != vb:
            summary["after changed partial vertices"] += len(vb)
            summary["after changed partial max vertex error"] = max(
                summary["after changed partial max vertex error"], max(errors)
            )
        if va != vb:
            change = (
                "new complete"
                if complete_b and not complete_a
                else "other changed contour"
            )
            summary[change + " max vertex error"] = max(
                summary[change + " max vertex error"], max(errors)
            )
            summary[change + " vertices outside 3%"] += sum(
                error > 0.03 for error in errors
            )
            details[kind, change] = max(
                details.get((kind, change), (0.0,)),
                (max(errors), seed, vb[errors.index(max(errors))]),
            )
            if complete_b:
                relative = np.array(vb) - oracle.center[list(pair)]
                for point in relative:
                    lo = oracle.center[list(pair)] + 0.97 * point
                    hi = oracle.center[list(pair)] + 1.03 * point
                    lower = oracle.gap(dict(zip(pair, lo))) / TARGET
                    upper = oracle.gap(dict(zip(pair, hi))) / TARGET
                    summary[change + " radial bracket failures"] += (
                        not lower < 1.0 < upper
                    )
    return stats, details


def compare_double(path, npoints, pair=(0, 1)):
    data = read(path)
    stats = defaultdict(Counter)
    for (kind, seed, single), float_fit in data.items():
        key = (kind, seed, False)
        if not single or key not in data:
            continue
        candidate = data[key]
        chosen = stats[kind]
        if len(candidate[2]) != npoints:
            chosen["double incomplete"] += 1
            continue
        oracle = Profile(kind, seed)
        errors = [
            abs(oracle.gap({pair[0]: x, pair[1]: y}) / TARGET - 1.0)
            for x, y in candidate[2]
        ]
        chosen["double worst error"] = max(chosen["double worst error"], max(errors))
        chosen["double contours"] += 1
        chosen["double vertex errors over 3%"] += sum(error > 0.03 for error in errors)
        chosen["double calls"] += candidate[3][0]
        if len(float_fit[2]) == npoints:
            chosen["paired calls (float)"] += float_fit[3][0]
            chosen["paired calls (double)"] += candidate[3][0]
            chosen["both complete"] += 1
    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline")
    parser.add_argument("candidate")
    parser.add_argument("--points", type=int, default=8)
    parser.add_argument("--double-reference", action="store_true")
    parser.add_argument("--pair", nargs=2, type=int, default=(0, 1))
    args = parser.parse_args()
    stats, details = compare(args.baseline, args.candidate, args.points, args.pair)
    for key, counts in stats.items():
        print(key, dict(counts))
    for key, records in details.items():
        print("worst", key, records)
    if args.double_reference:
        for key, counts in compare_double(
            args.candidate, args.points, args.pair
        ).items():
            print("reference", key, dict(counts))
