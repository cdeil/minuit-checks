"""Score exact controls and distinguish retained sides from newly valid sides."""

import argparse
import json
from collections import Counter, defaultdict

import numpy as np
from controls import Quadratic


def read(file):
    with open(file) as handle:
        return {(r[0], r[1]): r[3:] for r in map(json.loads, handle)}


def compare(base, candidate):
    assert base.keys() == candidate.keys()
    metrics = defaultdict(Counter)
    statuses = defaultdict(Counter)
    maxes = defaultdict(dict)

    def peak(kind, metric, value, seed, *extra):
        previous = maxes[kind].get(metric)
        if previous is None or value > previous[0]:
            maxes[kind][metric] = (float(value), seed, *extra)

    for (kind, seed), row in candidate.items():
        h = base[kind, seed]
        stats = metrics[kind]
        _method, reason, original, extra, budget, final, _intermediate, _model = row[4]
        statuses[kind][reason] += 1
        stats["outer valid"] += row[0][0]
        stats["outer changed"] += row[0][0] != h[0][0]
        stats["extra callbacks"] += extra
        stats["budget violations"] += extra > budget
        stats["parent callbacks"] += row[0][-1][0]
        stats["minos callbacks"] += sum(e[-1][0] for e in row[1])
        stats["contour callbacks"] += row[3][0]
        stats["complete contours"] += len(row[2]) == 8
        stats["gained complete contours"] += len(h[2]) < 8 and len(row[2]) == 8
        stats["lost complete contours"] += len(h[2]) == 8 and len(row[2]) < 8
        if not row[0][0]:
            continue
        oracle = Quadratic(kind, seed)
        p = np.asarray(row[0][4])
        c = np.linalg.inv(oracle.matrix)
        scale = np.sqrt(np.diag(c))
        olderror = float(max(abs(np.asarray(h[0][4]) - oracle.true_center) / scale))
        newerror = float(max(abs(p - oracle.true_center) / scale))
        stats["adopted"] += reason == "adopted"
        if reason == "adopted":
            stats["adopted center farther"] += newerror > olderror
            stats["adopted center >3%"] += newerror > 0.03
            stats["adopted precision changed"] += final[12] != original[12]
            stats["adopted covariance lost"] += (
                final[1] != 3 or not final[6] or not final[7] or final[8]
            )
            stats["adopted EDM worse"] += final[3] > original[3]
            peak(kind, "adopted center error", newerror, seed)
            peak(kind, "adopted center worsening", newerror - olderror, seed)
            root = np.linalg.cholesky(c)
            final_cov = np.asarray(final[5]).reshape(c.shape)
            relative_cov = np.linalg.solve(root, np.linalg.solve(root, final_cov).T).T
            if kind not in ("near-bound", "active-bound"):
                peak(
                    kind,
                    "adopted covariance eigen error",
                    max(abs(np.linalg.eigvalsh(relative_cov) - 1)),
                    seed,
                )
        for actual, old in zip(row[1], h[1], strict=True):
            i = actual[0]
            for sign, e, o in zip((-1, 1), actual[1:3], old[1:3]):
                stats["valid sides"] += e[0]
                stats["new sides"] += e[0] and not o[0]
                stats["lost sides"] += o[0] and not e[0]
                if not e[0]:
                    continue
                target, at_limit = oracle.endpoint(i, sign)
                if at_limit or e[1]:
                    stats["true/returned limit disagreement"] += bool(e[1]) != at_limit
                    continue
                denom = target - oracle.true_center[i]
                coord = abs((e[2] - target) / denom)
                disp = abs(((e[2] - p[i]) - denom) / denom)
                level = abs(oracle.gap({i: e[2]}) - 1.0)
                for name, value in (
                    ("coordinate", coord),
                    ("signed", disp),
                    ("level", level),
                ):
                    stats[name + " >3%"] += value > 0.03
                    stats["new " + name + " >3%"] += not o[0] and value > 0.03
                    peak(kind, name, value, seed, i, sign, reason)
        if len(row[2]) == 8:
            target = -2 * np.log(0.32)
            for x, y in row[2]:
                if abs(y - oracle.lower) <= 1e-10 * max(1.0, abs(y)):
                    continue
                level = abs(oracle.gap({0: x, 1: y}) / target - 1)
                stats["contour vertices >3%"] += level > 0.03
                peak(kind, "contour vertex level", level, seed, x, y, reason)
    return {
        "metrics": {k: {m: int(v) for m, v in d.items()} for k, d in metrics.items()},
        "outcomes": statuses,
        "maxima": maxes,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline")
    parser.add_argument("candidate")
    args = parser.parse_args()
    print(json.dumps(compare(read(args.baseline), read(args.candidate)), indent=2))


if __name__ == "__main__":
    main()
