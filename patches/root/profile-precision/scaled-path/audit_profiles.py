"""Audit likelihood JSONL using closed-form and independent SciPy references.

Run with two likeness.py --contours output paths from matched replays.
Dependencies: NumPy, SciPy. The _trial module and a ROOT build are unnecessary.
"""

import argparse
import ast
import json
import math
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.optimize import brentq, least_squares, minimize_scalar

KINDS = {"gauss": 2, "expdecay": 3, "poisson": 4}
LEVEL = -2 * math.log(0.32)


def load(path):
    rows = {}
    for line in Path(path).read_text().splitlines():
        kind, seed, single, *row = json.loads(line)
        key = (kind, seed, single)
        assert key not in rows, key
        rows[key] = row
    return rows


def extract_definition(path, name):
    tree = ast.parse(Path(path).read_text())
    body = [node for node in tree.body if getattr(node, "name", None) == name]
    namespace = {"np": np, "math": math}
    exec(compile(ast.Module(body=body, type_ignores=[]), path, "exec"), namespace)  # noqa: S102 - extract local reference definitions only
    return namespace[name]


class Oracle:
    def __init__(self, kind, seed, rounded=False):
        self.kind = kind
        self.up = 1.0 if kind == "expdecay" else 0.5
        rng = np.random.default_rng(seed)
        if kind == "gauss":
            self.y = rng.normal(1, 2, size=200)
            if rounded:
                self.y = self.y.astype(np.float32).astype(float)
            self.center = np.array([self.y.mean(), self.y.std()])
            self.zero = 0.0
            self.bounds = [(-np.inf, np.inf), (0.1, np.inf)]
        elif kind == "expdecay":
            self.x = np.linspace(0, 10, 40)
            if rounded:
                self.x = self.x.astype(np.float32).astype(float)
                self.y = (
                    (
                        5 * np.exp(-self.x.astype(np.float32) / 2)
                        + 1
                        + 0.1 * rng.normal(size=40)
                    )
                    .astype(np.float32)
                    .astype(float)
                )
                self.noise_scale = float(np.float32(0.1))
            else:
                self.y = 5 * np.exp(-self.x / 2) + 1 + 0.1 * rng.normal(size=40)
                self.noise_scale = 0.1
            self.bounds = [(-np.inf, np.inf), (0.1, np.inf), (-np.inf, np.inf)]
            self.center = np.array([4.0, 1.5, 0.5])
            self.zero, self.center = self.opt({})
        else:
            self.x = np.arange(30)
            self.y = rng.poisson(20 + 80 * np.exp(-0.5 * ((self.x - 15) / 3.0) ** 2))
            self.bounds = [(0.0, np.inf), (0.0, np.inf), (-np.inf, np.inf), (0.5, 10.0)]
            last = (np.inf, None)
            for start in ([15, 60, 14, 4], [20, 80, 16, 2], [30, 60, 13, 6]):
                self.center = np.array(start, dtype=float)
                fit = self.opt({})
                if fit[0] < last[0]:
                    last = fit
            self.zero, self.center = last

    def poisson(self, fixed):
        params = self.center.copy()
        for i, v in fixed.items():
            params[i] = v
        free = [i for i in range(4) if i not in fixed]
        y = self.y
        positive = y > 0
        observed = y[positive]

        def residual(some, derivative=False):
            params[free] = some
            b, s, mu, sigma = params
            z = (self.x - mu) / sigma
            shape = np.exp(-0.5 * z**2)
            rate = np.maximum(b + s * shape, 1e-250)
            diff = (rate[positive] - observed) / observed
            small = abs(diff) < 1e-4
            d = diff[small]
            gap = np.empty_like(diff)
            gap[small] = d**2 * (0.5 - d * (1 / 3 - d * (0.25 - d / 5)))
            gap[~small] = diff[~small] - np.log(
                rate[positive][~small] / observed[~small]
            )
            r = np.sqrt(2 * rate)
            r[positive] = np.sign(diff) * np.sqrt(2 * observed * gap)
            if not derivative:
                return r
            slope = np.empty_like(r)
            slope[~positive] = 1 / r[~positive]
            near = abs(diff) < 1e-10
            rslope = np.empty_like(diff)
            rslope[near] = 1 / np.sqrt(observed[near])
            rslope[~near] = (diff[~near] / r[positive][~near]) * (
                observed[~near] / rate[positive][~near]
            )
            slope[positive] = rslope
            jac = np.column_stack(
                (
                    np.ones(len(z)),
                    shape,
                    s * shape * z / sigma,
                    s * shape * z**2 / sigma,
                )
            )
            return (slope[:, None] * jac)[:, free]

        if not free:
            r = residual([])
            return 0.5 * (r @ r), params
        low, high = map(np.array, zip(*(self.bounds[i] for i in free)))
        solution = least_squares(
            residual,
            params[free],
            jac=lambda t: residual(t, True),
            bounds=(low, high),
            x_scale="jac",
            ftol=2e-12,
            xtol=2e-12,
            gtol=2e-12,
        )
        if not solution.success:
            raise RuntimeError(solution.message)
        params[free] = solution.x
        return solution.cost, params

    def decay(self, fixed):
        def at_rate(rate):
            # Scaling the exponential column gives a stable linear limit as rate -> 0.
            fit = self.y.copy()
            if 0 not in fixed and 2 not in fixed:
                column = -self.x if rate == 0 else np.expm1(-self.x * rate) / rate
                column -= column.mean()
                fit -= fit.mean()
                slope = float((fit @ column) / (column @ column))
                fit -= slope * column
                amp = slope / rate if rate else np.inf
                c = self.y.mean() - amp * np.exp(-self.x * rate).mean()
            else:
                shape = np.exp(-self.x * rate)
                if 2 in fixed:
                    fit -= fixed[2]
                if 0 in fixed:
                    amp = fixed[0]
                else:
                    amp = float((fit @ shape) / (shape @ shape))
                fit -= amp * shape
                c = fixed[2] if 2 in fixed else fit.mean()
                if 2 not in fixed:
                    fit -= c
            tau = 1 / rate if rate else np.inf
            return float((fit @ fit) / self.noise_scale**2), np.array([amp, tau, c])

        if 1 in fixed:
            return at_rate(1 / fixed[1])
        nodes = np.r_[0, np.geomspace(1e-4, 10, 29)]
        vals = [at_rate(rate)[0] for rate in nodes]
        results = [at_rate(nodes[0]), at_rate(nodes[-1])]
        for i in range(1, len(nodes) - 1):
            if vals[i] <= vals[i - 1] and vals[i] <= vals[i + 1]:
                result = minimize_scalar(
                    lambda x: at_rate(x)[0],
                    method="bounded",
                    bounds=(nodes[i - 1], nodes[i + 1]),
                    options={"xatol": 1e-13},
                )
                results.append(at_rate(result.x))
        return min(results, key=lambda row: row[0])

    def opt(self, fixed):
        if self.kind == "poisson":
            return self.poisson(fixed)
        if self.kind == "expdecay":
            return self.decay(fixed)
        mu = fixed.get(0, self.center[0])
        distance = mu - self.center[0]
        sigma = fixed.get(1, math.hypot(self.center[1], distance))
        ratio = (self.center[1] / sigma) ** 2
        gap = (
            len(self.y) * 0.5 * (ratio - 1 - math.log(ratio) + (distance / sigma) ** 2)
        )
        return gap, np.array([mu, sigma])

    def gap(self, fixed):
        return (self.opt(fixed)[0] - self.zero) / self.up

    def root(self, i, sign, coord):
        center = self.center[i]
        limit = self.bounds[i][0 if sign < 0 else 1]
        max_width = abs(limit - center)
        if max_width == 0:
            return limit
        width = min(max_width, max(1e-8, 1.12 * abs(coord - center)))
        while self.gap({i: center + sign * width}) < 1:
            if width == max_width:
                return limit
            width = min(max_width, 1.7 * width)
        return center + sign * brentq(
            lambda x: self.gap({i: center + sign * x}) - 1, 0, width, xtol=2e-12
        )


def measure(stats, category, metric, value):
    stats[category, f"{metric} >3%"] += value > 0.03
    peak = (category, f"{metric} max")
    stats[peak] = max(stats[peak], value)


def relative_error(value, expected):
    if expected != 0:
        return abs((value - expected) / expected)
    return 0.0 if value == 0 else math.inf


def compare_double(stats, category, side, fit, reference, i, j):
    if not reference[0][0] or not reference[1][i][j][0]:
        stats[category, "valid side without double reference"] += 1
        return
    endpoint = reference[1][i][j][2]
    width = endpoint - reference[0][4][i]
    measure(
        stats,
        category,
        "endpoint versus double",
        relative_error(side - endpoint, width)
        if width == 0
        else abs((side - endpoint) / width),
    )
    measure(
        stats,
        category,
        "signed displacement versus double",
        relative_error(side - fit, width),
    )


def classify_case(entry):
    kind, seed, old, new, double, options = entry
    scores = Counter()
    rows = []
    oracle = Oracle(kind, seed)
    occ = {}
    targets = (("old", old), ("new", new), ("double", double))
    for label, section in targets:
        profiles = section[1]
        if not section[0][0]:
            continue
        for i, lower, upper, _ in profiles:
            for sign, j, side in ((-1, 1, lower), (1, 2, upper)):
                if not side[0]:
                    continue
                gained = label == "new" and not old[1][i][j][0]
                if options["only_gains"] and not gained:
                    continue
                category = "gained" if gained else label
                coord = side[2]
                center = oracle.center[i]
                fit = section[0][4][i]
                scores[category, "valid side"] += 1
                scores[category, "limited side"] += side[1]
                if label != "double":
                    compare_double(scores, category, coord, fit, double, i, j)

                direction = sign * (coord - center) > 0
                scores[category, "wrong sign truth"] += not direction
                identity = (i, sign, coord)
                if identity not in occ:
                    gap, p = oracle.opt({i: coord})
                    level = (gap - oracle.zero) / oracle.up
                    endpoint = oracle.root(i, sign, coord)
                    occ[identity] = level, p, endpoint
                level, p, endpoint = occ[identity]
                radius = endpoint - center
                coordinate_error = relative_error(coord - center, radius)
                displacement_error = relative_error(coord - fit, radius)
                measure(scores, category, "endpoint versus truth", coordinate_error)
                measure(
                    scores,
                    category,
                    "signed displacement versus truth",
                    displacement_error,
                )
                if side[1]:
                    scores[category, "limit wrongly clipped"] += level > 1.03
                else:
                    level_error = abs(level - 1)
                    measure(scores, category, "profile level versus truth", level_error)
                    scores[category, "endpoint or profile level >3%"] += (
                        max(level_error, coordinate_error) > 0.03
                    )
                    if level_error > 0.025 or gained:
                        rows.append(
                            (
                                category,
                                "side",
                                level_error,
                                seed,
                                i,
                                sign,
                                coord,
                                level,
                                coordinate_error,
                                p.tolist(),
                            )
                        )
        vertices = section[2]
        if len(set(map(tuple, vertices))) != 8:
            continue
        gained = label == "new" and len(set(map(tuple, old[2]))) != 8
        if options["only_gains"] and not gained:
            continue
        category = "gained" if gained else label
        scores[category, "complete contour"] += 1
        errors = []
        for i, (x, y) in enumerate(vertices):
            identity = ("contour", x, y)
            if identity not in occ:
                occ[identity] = oracle.gap({0: x, 1: y}) / LEVEL
            level = occ[identity]
            err = abs(level - 1)
            errors.append(err)
            if err > 0.025 or gained:
                rows.append((category, "contour", err, seed, i, x, y, level))
        assert np.isfinite(errors).all(), (kind, seed, label, vertices)
        scores[category, "contour vertices >3%"] += sum(e > 0.03 for e in errors)
        scores[category, "contours with any >3%"] += max(errors) > 0.03
        scores[category, "contour level max"] = max(
            scores[category, "contour level max"], max(errors)
        )
    return kind, scores, rows


def pairing(old, new):
    assert old.keys() == new.keys()
    stats = {}
    for key in old:
        kind, _seed, single = key
        a, b = old[key], new[key]
        s = stats.setdefault(kind, Counter())
        assert a[0] == b[0], key
        if not single:
            assert a == b, key
            continue
        s["paired"] += 1
        s["valid parents"] += a[0][0]
        assert len(a[1]) == len(b[1]) == (KINDS[kind] if a[0][0] else 0), key
        for label, row in (("old", a), ("new", b)):
            s[label, "parent fcn"] += row[0][-1][0]
            s[label, "contour fcn"] += row[3][0]
            s[label, "contour fcn mismatches"] += row[3][0] != row[3][-1]
            s[label, "all reported input vector failures"] += row[0][-1][2] + row[3][2]
            s[label, "complete"] += len(set(map(tuple, row[2]))) == 8
        for i, (x, y) in enumerate(zip(a[1], b[1], strict=True)):
            assert x[0] == y[0] == i, key
            s["old intervals"] += x[1][0] and x[2][0]
            s["new intervals"] += y[1][0] and y[2][0]
            s["profile call delta max"] = max(
                s["profile call delta max"], y[3][0] - x[3][0]
            )
            assert y[3][0] >= x[3][0], (key, i, x[3], y[3])
            assert y[3][0] - x[3][0] <= (48 + 34 * KINDS[kind]) * sum(
                not status[0] for status in x[1:3]
            ), (key, i, x, y)
            for label, row in (("old", x), ("new", y)):
                s[label, "profile fcn"] += row[3][0]
                s[label, "profile fcn mismatches"] += row[3][0] != row[3][-1]
                s[label, "all reported input vector failures"] += row[3][2]
            for sign, j in ((-1, 1), (1, 2)):
                if x[j][0]:
                    assert x[j] == y[j], (key, i, j, x[j], y[j])
                    s["old valid preserved"] += 1
                elif y[j][0]:
                    s["gained sides"] += 1
                    s["gained limited"] += y[j][1]
                if y[j][0]:
                    assert sign * (y[j][2] - b[0][4][i]) > 0, (key, i, j, y)
                    assert math.isfinite(y[j][2])
        if len(set(map(tuple, a[2]))) == 8:
            assert a[2] == b[2], key
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline")
    parser.add_argument("candidate")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--only-gains", action="store_true")
    parser.add_argument("--max-seed", type=int, default=2000)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    base, trial = load(args.baseline), load(args.candidate)
    if not __debug__:
        raise RuntimeError("Enable assertions to check every record")
    if args.max_seed < 1 or args.workers < 1:
        parser.error("Expected positive --max-seed and --workers")
    expected = {
        (kind, seed, single)
        for kind in KINDS
        for seed in range(args.max_seed)
        for single in (True, False)
    }
    if not expected.issubset(base):
        raise ValueError("Missing likelihood rows")
    for kind, stats in pairing(base, trial).items():
        print(kind, "pairing", dict(stats), flush=True)
    stats = {kind: Counter() for kind in KINDS}
    rows = {kind: [] for kind in KINDS}
    jobs = (
        (
            kind,
            seed,
            base[key],
            trial[key],
            base[kind, seed, False],
            {"only_gains": args.only_gains},
        )
        for key in base
        for kind, seed, single in [key]
        if single and seed < args.max_seed
    )
    with Pool(args.workers) as pool:
        for kind, counts, points in pool.imap_unordered(
            classify_case, jobs, chunksize=4
        ):
            for key, value in counts.items():
                if key[1].endswith(" max"):
                    stats[kind][key] = max(stats[kind][key], value)
                else:
                    stats[kind][key] += value
            rows[kind].extend(points)
    for kind, counts in stats.items():
        print(
            kind,
            "truth",
            {
                key: value.item() if isinstance(value, np.generic) else value
                for key, value in sorted(counts.items())
            },
        )
        for cat in ("gained", "old", "new", "double"):
            for typ in ("side", "contour"):
                matching = [r for r in rows[kind] if r[:2] == (cat, typ)]
                print(
                    kind,
                    cat,
                    typ,
                    "worst",
                    max(matching, key=lambda r: r[2], default=None),
                )
    if args.output:
        for group in rows.values():
            group.sort(key=lambda point: point[:5])
        args.output.write_text(json.dumps(rows, indent=2) + "\n")


if __name__ == "__main__":
    main()
