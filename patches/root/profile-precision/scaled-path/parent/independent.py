"""Audit the combined fit against independent profiles and paired double fits."""

import argparse
import json
import math
import sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.append(str(Path(__file__).resolve().parents[1]))
from audit_profiles import KINDS, LEVEL, Oracle, load


def audit(item):
    (kind, seed, single), row, double, baseline = item
    assert single and row[0][0] == baseline[0][0]
    stats = Counter(fits=1)
    for label, record in (("original", baseline), ("trial", row)):
        stats[label + " calls"] += (
            record[0][-1][0] + sum(z[-1][0] for z in record[1]) + record[3][0]
        )
        stats[label + " intervals"] += sum(bool(x[1][0] and x[2][0]) for x in record[1])
        stats[label + " contours"] += len(record[2]) == 8
        stats[label + " sides"] += sum(z[0] for x in record[1] for z in x[1:3])
        stats[label + " nonfinite MINOS inputs"] += sum(x[-1][2] for x in record[1])
        stats[label + " MINOS count difference"] += sum(
            x[-1][0] - x[-1][-1] for x in record[1]
        )
    stats["nonfinite contour input vectors"] += row[3][2]
    stats["contour count difference"] += row[3][0] - row[3][-1]
    if row[3][2]:
        print(kind, seed, "nonfinite contour inputs", row[3][2], file=sys.stderr)
    stats["lost complete"] += int(len(baseline[2]) == 8 and len(row[2]) != 8)
    if not row[0][0]:
        assert not row[1] and not row[2]
        stats["invalid parents"] += 1
        return kind, stats
    oracle = Oracle(kind, seed)
    assert len(row[1]) == KINDS[kind]

    def error(label, value):
        assert np.isfinite(value)
        stats[label + " >3%"] += int(value > 0.03)
        if value > 0.03:
            print(kind, seed, label, value, file=sys.stderr)
        stats[label + " max"] = max(stats[label + " max"], float(value))

    for i, lo, hi, counters in row[1]:
        assert counters[0] >= 0
        for sign, side, index in ((-1, lo, 1), (1, hi, 2)):
            if not side[0]:
                stats["missing side"] += 1
                stats["lost valid side"] += baseline[1][i][index][0]
                continue
            stats["at limit"] += int(side[1])
            x = side[2]
            fit_error = x - row[0][4][i]
            assert sign * fit_error > 0
            stats["sides"] += 1
            r = oracle.root(i, sign, x)
            reference = r - oracle.center[i]
            error("endpoint", abs((x - r) / reference))
            error("signed", abs(fit_error / reference - 1))
            error("level", abs(oracle.gap({i: x}) - 1))
            if not double[0][0] or not double[1][i][index][0]:
                stats["missing double side"] += 1
                continue
            dr = double[1][i][index][2]
            error("signed vs double", abs(fit_error / (dr - double[0][4][i]) - 1))
    vertices = np.asarray(row[2])
    if len(vertices) != 8:
        stats["incomplete"] += 1
        return kind, stats
    stats["complete"] += 1
    center = oracle.center[:2]
    rays = vertices - center
    following = np.roll(rays, -1, axis=0)
    angles = np.arctan2(
        rays[:, 0] * following[:, 1] - rays[:, 1] * following[:, 0],
        (rays * following).sum(axis=1),
    )
    stats["invalid winding"] += int(
        not (np.all(angles > 0) and abs(angles.sum() - 2 * math.pi) < 1e-10)
    )
    for ray in rays:

        def rise(scale, ray=ray):
            x, y = center + scale * ray
            return oracle.gap({0: x, 1: y}) / LEVEL

        stats["vertices"] += 1
        error("contour", abs(rise(1) - 1))
        # A true radius between r/1.03 and r/0.97 implies error <= 3% of that true radius.
        stats["no radial bracket"] += int(not rise(1 / 1.03) <= 1 <= rise(1 / 0.97))
    return kind, stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Enable assertions to check every record")
    base = load(args.work / "scores/likelihood-base.jsonl")
    candidate = load(args.work / "parent/model-calibrated-checked.jsonl")
    assert candidate
    assert set(candidate) == {key for key in base if key[2]}
    entries = [
        (key, row, base[key[0], key[1], False], base[key])
        for key, row in candidate.items()
    ]
    stats = {kind: Counter() for kind in KINDS}
    with Pool(args.workers) as pool:
        for kind, counts in pool.imap_unordered(audit, entries, chunksize=16):
            for name, value in counts.items():
                if name.endswith(" max"):
                    stats[kind][name] = max(stats[kind][name], value)
                else:
                    stats[kind][name] += value
    print(json.dumps(stats, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
