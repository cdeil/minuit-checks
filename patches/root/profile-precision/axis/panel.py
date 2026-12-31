"""Paired default-precision contour axis checks on deterministic exact targets."""

import argparse
import json
import math
import os
from collections import Counter, defaultdict

import numpy as np
from _trial import run

FREE = (-math.inf, math.inf)
CUTS = {
    "lower-3%": (-0.03, False),
    "symmetric-3%": (0.03, False),
    "lower-1%": (-0.01, False),
    "symmetric-1%": (0.01, False),
    "including-bounds-3%": (-0.03, True),
}


def call(case, cut=0.0, include_limits=False):
    objective, start, steps, bounds, _level, up = case
    os.environ["AXIS_THRESHOLD"] = str(cut)
    os.environ.pop("AXIS_INCLUDE_LIMITS", None)
    if include_limits:
        os.environ["AXIS_INCLUDE_LIMITS"] = "1"
    return run(objective, None, start, steps, bounds, 0.0, up, [], (0, 1), 1, False)


def decision(row, cut, include_limits):
    if not row[3] or (row[2] and not include_limits):
        return False
    return row[6] < 1.0 + cut if cut < 0 else abs(row[6] - 1.0) > cut


def score_poly(case, output):
    _, _, _, bounds, gap, up = case
    if gap is None:
        return None
    worst = 0.0
    for x, y in output[2]:
        value = gap(x, y) / up
        allowed_edge = any(
            math.isclose(value, limit, rel_tol=0.0, abs_tol=1.0e-10)
            for value, (lower, upper) in zip((x, y), bounds)
            for limit in (lower, upper)
            if math.isfinite(limit)
        )
        residual = max(0.0, value - 1.0) if allowed_edge else abs(value - 1.0)
        worst = max(worst, residual)
    return float(worst)


def witness():
    def objective(x, y):
        u = y + 0.8 * x
        weight = 0.5 + u / (1.0 + u * u)
        return x * x + 0.2 * (u * u - 1.0) ** 2 + (0.1 - 0.875 * x * x) * weight

    return objective, (0.0, -1.0), (0.1, 0.1), (FREE, FREE), objective, 1.0


def boundary():
    def objective(x, y):
        return x * x + y * y

    return objective, (0.25, 0.1), (0.1, 0.1), ((-0.6, 0.6), FREE), objective, 1.0


def valley(cx, cy, sx, sy, skew, corr, offset):
    def gap(x, y):
        a, b = (x - cx) / sx, (y - cy) / sy
        u = b - corr * a
        return a * a + u * u * (1.0 + skew * u + 0.4 * (skew * u) ** 2)

    def objective(x, y):
        return offset + gap(x, y)

    return gap, objective


def wells(slope, r, bend, stiffness):
    def projected(x, y):
        return x * x + y * y + min(0.0, 0.1 + slope * x * x)

    def full(x, y, z):
        u = z + r * x + bend * y
        return (
            x * x
            + y * y
            + stiffness * (u * u - 1.0) ** 2
            + (0.1 + slope * x * x) * (0.5 + u / (1.0 + u * u))
        )

    return projected, full


def geometries(count):
    rng = np.random.default_rng(692438)
    yield "witness", 0, witness()
    yield "boundary", 0, boundary()

    for i in range(count):
        cx, cy = rng.uniform(-5.0, 5.0, 2)
        sx, sy = 10.0 ** rng.uniform(-1.3, 1.3, 2)
        corr = rng.uniform(-0.94, 0.94)
        offset = float(rng.choice([0.0, 128.0, 4096.0, 65536.0]))
        skew = rng.uniform(-1.2, 1.2)
        fixed = rng.uniform(0.25, 0.85)
        lx, ux = cx - fixed * sx, cx + fixed * sx
        ly, uy = cy - fixed * sy, cy + fixed * sy
        start = (cx + rng.uniform(-0.12, 0.12) * sx, cy + rng.uniform(-0.12, 0.12) * sy)
        steps = (0.25 * sx, 0.25 * sy)

        gap, objective = valley(cx, cy, sx, sy, skew, corr, offset)

        yield "smooth unbounded", i, (objective, start, steps, (FREE, FREE), gap, 1.0)
        yield (
            "one coordinate limited",
            i,
            (objective, start, steps, ((lx, ux), FREE), gap, 1.0),
        )
        yield (
            "two coordinates limited",
            i,
            (objective, start, steps, ((lx, ux), (ly, uy)), gap, 1.0),
        )

        r = rng.uniform(0.2, 3.8)
        stiffness = 10.0 ** rng.uniform(-1.0, 1.0)
        slope = rng.uniform(-1.2, 2.0)
        bend = rng.uniform(-1.0, 1.0)

        projected, full = wells(slope, r, bend, stiffness)
        if slope > -1.0:
            yield (
                "hidden nuisance",
                i,
                (
                    full,
                    (0.0, 0.0, -1.0),
                    (0.1, 0.1, 0.1),
                    (FREE, FREE, FREE),
                    projected,
                    1.0,
                ),
            )


def likelihoods(count):
    from likeness import make_function

    make = make_function()
    for kind in ("gauss", "expdecay", "poisson"):
        for seed in range(count):
            fun, params, up, limits = make(kind, seed, np.float64)
            start = list(params.values())
            bounds = [
                tuple(
                    value if value is not None else sign * math.inf
                    for value, sign in zip(limits.get(name, (None, None)), (-1, 1))
                )
                for name in params
            ]
            steps = [0.01 * abs(v) if abs(v) > 0 else 0.1 for v in start]
            yield (
                kind,
                seed,
                (fun, start, steps, bounds, None, -2 * up * math.log(0.32)),
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=400)
    parser.add_argument("--likelihoods", type=int, default=0)
    args = parser.parse_args()
    groups = defaultdict(Counter)
    examples = {}
    for family, seed, case in list_cases(args.count, args.likelihoods):
        baseline = call(case)
        summary = groups[family]
        summary["attempts"] += 1
        worst = score_poly(case, baseline) if len(baseline[2]) == 8 else None
        complete = len(baseline[2]) == 8
        good = complete and worst is not None and worst <= 0.03
        summary["full"] += complete
        summary["good exact"] += good
        summary["inaccurate exact"] += complete and worst is not None and worst > 0.03
        summary["with bound anchors"] += any(r[2] for r in baseline[4])
        summary["full with bound anchors"] += complete and any(
            r[2] for r in baseline[4]
        )
        for key, (cut, include_limits) in CUTS.items():
            reject = any(decision(r, cut, include_limits) for r in baseline[4])
            rerun = reject or seed < 4
            if rerun:
                current = call(case, cut, include_limits)
                assert current[:2] == baseline[:2]
                if not reject:
                    assert current == baseline, (family, seed, key)
                else:
                    assert len(current[2]) < 8 and current[3][0] <= baseline[3][0]
                    if complete:
                        summary[key + " lost full"] += 1
                        summary[key + " lost good exact"] += int(good)
                        summary[key + " stopped inaccurate"] += int(
                            worst is not None and worst > 0.03
                        )
                        key_name = family + " " + key + (" good" if good else " other")
                        examples.setdefault(
                            key_name,
                            (seed, worst, baseline[4], baseline[3][0], current[3][0]),
                        )
        if family in ("witness", "boundary"):
            print(family, json.dumps(baseline))
    print("counts", json.dumps(groups, sort_keys=True))
    print("examples", json.dumps(examples, sort_keys=True))


def list_cases(count, likelihood_count):
    yield from geometries(count)
    if likelihood_count:
        yield from likelihoods(likelihood_count)


if __name__ == "__main__":
    main()
