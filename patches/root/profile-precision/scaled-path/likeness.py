"""Paired standalone MINOS replay with the published NumPy FCNs and a separate oracle."""

import argparse
import ast
import json
import math
import os
from collections import Counter
from pathlib import Path

import numpy as np
from _trial import run

RESEARCH = Path(
    os.environ.get(
        "MINUIT_RESEARCH",
        Path.home() / "code/projects/minuit-checks/patches/root/profile-precision",
    )
)


def make_function():
    path = RESEARCH.parents[1] / "audit-2026-12-30/probes/minos-precision-float32.py"
    tree = ast.parse(path.read_text())
    body = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "make"
    ]
    namespace = {"np": np}
    exec(compile(ast.Module(body=body, type_ignores=[]), path, "exec"), namespace)  # noqa: S102 - extract local reference definitions only
    return namespace["make"]


def bisect(function, low, high):
    assert function(low) <= 0 <= function(high), (low, high)
    for _ in range(48):
        middle = 0.5 * (low + high)
        if function(middle) < 0:
            low = middle
        else:
            high = middle
    return 0.5 * (low + high)


class Profile:
    def __init__(self, kind, seed):
        self.kind = kind
        self.up = 1.0 if kind == "expdecay" else 0.5
        rng = np.random.default_rng(seed)
        if kind == "gauss":
            observations = rng.normal(1, 2, size=200)
            self.center = np.array([observations.mean(), observations.std()])
            self.zero = 0.0
            self.count = len(observations)
            return
        if kind == "expdecay":
            self.x = np.linspace(0, 10, 40)
            self.y = 5 * np.exp(-self.x / 2) + 1 + 0.1 * rng.normal(size=40)
            self.center = np.array([4.0, 1.5, 0.5])
            self.lower = np.array([-np.inf, 0.1, -np.inf])
            self.upper = np.full(3, np.inf)
        else:
            self.x = np.arange(30)
            self.y = rng.poisson(20 + 80 * np.exp(-0.5 * ((self.x - 15) / 3.0) ** 2))
            self.center = np.array([15.0, 60.0, 14.0, 4.0])
            self.lower = np.array([0.0, 0.0, -np.inf, 0.5])
            self.upper = np.array([np.inf, np.inf, np.inf, 10.0])
            self.c = np.ones(30)
        self.zero, self.center = self.optimize({}, relaxed=False)

    def cost(self, p):
        if self.kind == "expdecay":
            amp, tau, c = p
            x = self.x / tau
            e = np.exp(-x)
            r = 10 * (amp * e + c - self.y)
            J = 10 * np.column_stack((e, amp * e * x / tau, np.ones_like(e)))
            return r @ r, 2 * J.T @ r, 2 * J.T @ J
        b, s, mu, sigma = p
        z = (self.x - mu) / sigma
        e = np.exp(-0.5 * z**2)
        rate = b + s * e
        if np.any(rate <= 0):
            return np.inf, None, None
        # The saturated Poisson NLL is kept separate so the independent
        # solver works on signed differences at small FCN levels.
        positive = self.y > 0
        observed = self.y[positive]
        d = (rate[positive] - observed) / observed
        v = float(np.sum(observed * (d - np.log1p(d))) + np.sum(rate[~positive]))
        J = np.column_stack((self.c, e, s * e * z / sigma, s * e * z**2 / sigma))
        grad = J.T @ ((rate - self.y) / rate)
        hes = J.T @ ((self.y / rate**2)[:, None] * J)
        multiplier = (rate - self.y) / rate
        hes[1, 2] += multiplier @ (e * z / sigma)
        hes[2, 1] = hes[1, 2]
        hes[1, 3] += multiplier @ (e * z**2 / sigma)
        hes[3, 1] = hes[1, 3]
        hes[2, 2] += multiplier @ (s * e * (z**2 - 1) / sigma**2)
        hes[2, 3] += multiplier @ (s * e * (z**3 - 2 * z) / sigma**2)
        hes[3, 2] = hes[2, 3]
        hes[3, 3] += multiplier @ (s * e * (z**4 - 3 * z**2) / sigma**2)
        return v, grad, hes

    def optimize(self, fixed, relaxed=True):
        p = self.center.copy()
        free = np.ones(len(p), dtype=bool)
        for i, x in fixed.items():
            free[i] = False
            p[i] = x
        if np.any((p < self.lower) | (p > self.upper)):
            return math.nan, p
        value, g, H = self.cost(p)
        if not np.any(free):
            return value, p
        for _ in range(70):
            scale = np.sqrt(np.diag(H)[free])
            gfree = g[free]
            Hfree = H[np.ix_(free, free)]
            if np.linalg.norm(gfree / scale, np.inf) < (3e-7 if relaxed else 3e-8):
                return value, p
            step = np.linalg.solve(Hfree, -gfree)
            if step @ gfree >= 0:
                step = -gfree / scale**2
            alpha = 1.0
            for _ in range(40):
                trial = p.copy()
                trial[free] += alpha * step
                if np.all((trial >= self.lower) & (trial <= self.upper)):
                    f1, g1, H1 = self.cost(trial)
                    if f1 <= value + 1e-4 * alpha * (step @ gfree) + 2e-13:
                        value, p, g, H = f1, trial, g1, H1
                        break
                alpha *= 0.5
            else:
                raise RuntimeError(
                    ("oracle line search stalled", self.kind, fixed, p, g)
                )
        raise RuntimeError(("oracle failed to converge", self.kind, fixed, p, g))

    def gap(self, fixed):
        if self.kind != "gauss":
            return (self.optimize(fixed)[0] - self.zero) / self.up
        center, width = self.center
        if set(fixed) == {0}:
            return self.count * math.log1p(((fixed[0] - center) / width) ** 2)
        mu = fixed.get(0, center)
        sigma = fixed[1]
        r = (width / sigma) ** 2
        return self.count * (r - 1.0 - math.log(r) + ((mu - center) / sigma) ** 2)

    def endpoint(self, i, sign, width):
        step = 1.2 * abs(width)
        center = self.center[i]
        key = self.gap
        while key({i: center + sign * step}) < 1:
            step *= 1.6
        return center + sign * bisect(
            lambda t: key({i: center + sign * t}) - 1, 0.0, step
        )


def run_panel(count, first, kinds, with_contours, import_parent):
    make = make_function()
    for kind in kinds:
        for seed in range(first, first + count):
            for formal, dtype, precision in (
                (True, np.float32, 1e-7),
                (False, np.float64, 0.0),
            ):
                f, start, up, limits = make(kind, seed, dtype)
                values = list(start.values())
                errors = [0.01 * abs(v) if abs(v) else 0.1 for v in values]
                bounds = [
                    tuple(
                        (value if value is not None else sign * math.inf)
                        for value, sign in zip(limits.get(name, (None, None)), (-1, 1))
                    )
                    for name in start
                ]
                reference = (
                    make(kind, seed, np.float64)[0]
                    if formal and import_parent
                    else None
                )
                plot = (0, 1) if with_contours else None
                level = -2 * up * math.log(0.32)
                parent, profiles, vertices, count_contour = run(
                    f,
                    None,
                    values,
                    errors,
                    bounds,
                    precision,
                    up,
                    range(len(values)),
                    plot,
                    1,
                    True,
                    reference,
                    level,
                )
                print(
                    json.dumps(
                        [kind, seed, formal, parent, profiles, vertices, count_contour],
                        allow_nan=True,
                    )
                )


def read(path):
    result = {}
    with open(path) as file:
        for ln in file:
            kind, seed, single, *data = json.loads(ln)
            result[kind, seed, single] = data
    return result


def compare(baseline, candidate, level_only):
    old = read(baseline)
    new = read(candidate)
    assert old.keys() == new.keys()
    data = {}
    worst = {}
    for key in old:
        kind, seed, single = key
        a, b = old[key], new[key]
        s = data.setdefault((kind, single), Counter())
        s["parents"] += bool(a[0][0])
        s["parent changes"] += a[0] != b[0]
        s["records changed"] += a != b
        if not a[0][0]:
            continue
        if single and len(a[1]) != len(b[1]):
            raise RuntimeError(("inconsistent row length", key))
        oracle = None
        for (i, *aa), (_, *bb) in zip(a[1], b[1], strict=True):
            for cat, sides in (("base", aa), ("new", bb)):
                s[cat + " intervals"] += all(row[0] for row in sides[:2])
                s[cat + " calls"] += sides[2][0]
                s[cat + " wrong call count"] += sides[2][0] != sides[2][-1]
                s[cat + " nonfinite"] += sides[2][2]
            for sign, x, y in zip((-1, 1), aa[:2], bb[:2]):
                s["preserved sides"] += x[0] and x == y
                s["lost sides"] += x[0] and not y[0]
                s["changed valid sides"] += x[0] and y[0] and x != y
                if x[0] or not y[0]:
                    continue
                s["added sides"] += 1
                if oracle is None:
                    oracle = Profile(kind, seed)
                target = oracle.center[i]
                coord = y[2]
                level_error = abs(oracle.gap({i: coord}) - 1.0)
                if level_only:
                    relative = coord - target
                    inside = oracle.gap({i: target + 0.97 * relative})
                    outside = oracle.gap({i: target + 1.03 * relative})
                    s["new without 3% bracket"] += (
                        relative * sign <= 0 or not inside < 1.0 < outside
                    )
                    reference = None
                else:
                    reference = oracle.endpoint(i, sign, coord - target)
                    coordinate_error = abs((coord - reference) / (reference - target))
                    s["worst new coord"] = max(s["worst new coord"], coordinate_error)
                    s["new outside 3%"] += max(level_error, coordinate_error) > 0.03
                s["worst new level"] = max(s["worst new level"], level_error)
                worst[kind] = max(
                    worst.get(kind, (0,)),
                    (level_error, seed, i, sign, coord, reference),
                )
        for cat, row in (("base", a), ("new", b)):
            s[cat + " contours"] += len(row[2]) == 8
            s[cat + " contour calls"] += row[3][0]
            s[cat + " contour nonfinite"] += row[3][2]
        s["preserved contours"] += len(a[2]) == 8 and a[2] == b[2]
        s["changed complete contours"] += len(a[2]) == len(b[2]) == 8 and a[2] != b[2]
        s["lost complete contours"] += len(a[2]) == 8 and len(b[2]) < 8
        if len(a[2]) < 8 and len(b[2]) == 8:
            if oracle is None:
                oracle = Profile(kind, seed)
            target = -2 * math.log(0.32)
            errors = [abs(oracle.gap({0: x, 1: y}) / target - 1) for x, y in b[2]]
            s["worst new contour level"] = max(
                s["worst new contour level"], max(errors)
            )
            s["new contour vertex outside 3%"] += sum(error > 0.03 for error in errors)
    for key, counts in data.items():
        print(key, dict(counts))
    print("worst", worst)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=100)
    parser.add_argument("--first", type=int, default=0)
    parser.add_argument("--kinds", nargs="+", default=("gauss", "expdecay", "poisson"))
    parser.add_argument("--contours", action="store_true")
    parser.add_argument("--import-parent", action="store_true")
    parser.add_argument("--compare", nargs=2)
    parser.add_argument("--level-only", action="store_true")
    args = parser.parse_args()
    if args.compare:
        compare(*args.compare, args.level_only)
    else:
        run_panel(args.count, args.first, args.kinds, args.contours, args.import_parent)


if __name__ == "__main__":
    main()
