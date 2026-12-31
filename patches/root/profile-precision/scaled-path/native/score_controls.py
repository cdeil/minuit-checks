"""Compare constrained exact quadratics and report changed coverage."""

import argparse
import json
import math
from collections import Counter

import numpy as np
from audit_profiles import LEVEL, load
from controls import Quadratic


def score(path, baseline):
    reference = load(baseline)
    result = {}
    for key, row in load(path).items():
        kind, seed, _ = key
        old = reference[key]
        q = Quadratic(kind, seed)
        stats = result.setdefault(kind, Counter())
        parent, intervals, contour, counts, _ = row
        stats["valid"] += parent[0]
        stats["lost valid"] += old[0][0] and not parent[0]
        stats["gained valid"] += parent[0] and not old[0][0]
        stats["complete contours"] += len(contour) == 8
        stats["lost complete contours"] += len(old[2]) == 8 and len(contour) != 8
        stats["gained complete contours"] += len(old[2]) != 8 and len(contour) == 8
        for label, rows in (
            ("parent", [parent[-1]]),
            ("MINOS", [item[-1] for item in intervals]),
            ("contour", [counts]),
        ):
            for actual, _, nonfinite, _, reported in rows:
                stats[label + " calls"] += actual
                stats[label + " count mismatch"] += actual != reported
                stats[label + " nonfinite inputs"] += nonfinite
        if not parent[0]:
            continue
        p = np.array(parent[4])
        displacement = p - q.true_center
        marginal = np.sqrt(np.diag(np.linalg.inv(q.matrix)))
        error = float(np.max(abs(displacement) / marginal))
        stats["center >3%"] += error > 0.03
        stats["max center fraction"] = max(stats["max center fraction"], error)
        if old[0][0]:
            old_error = np.max(abs(np.array(old[0][4]) - q.true_center) / marginal)
            stats["center improved"] += bool(error < old_error)
            stats["center worsened"] += bool(error > old_error)
        for i, lo, hi, _ in intervals:
            for sign, side in ((-1, lo), (1, hi)):
                if not side[0]:
                    continue
                stats["valid sides"] += 1
                endpoint, blocked = q.endpoint(i, sign)
                if blocked or side[1]:
                    stats["limited sides"] += 1
                    continue
                width = endpoint - q.true_center[i]
                signed = abs((side[2] - p[i]) / width - 1.0)
                level = abs(q.gap({i: side[2]}) - 1.0)
                stats["signed >3%"] += bool(signed > 0.03)
                stats["endpoint level >3%"] += bool(level > 0.03)
        if len(contour) == 8:
            for x, y in contour:
                error = abs(q.gap({0: x, 1: y}) / LEVEL - 1.0)
                stats["contour level >3%"] += not math.isfinite(error) or error > 0.03
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rows")
    parser.add_argument("--baseline", default="baseline-controls.jsonl")
    args = parser.parse_args()
    print(json.dumps(score(args.rows, args.baseline), indent=2))
