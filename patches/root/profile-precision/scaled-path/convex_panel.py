"""Exact two-parameter and independently scored strongly convex MINOS controls."""

import argparse
import ast
import itertools
import json
import math
import runpy
from collections import Counter

import numpy as np
from _trial import run
from likeness import RESEARCH, bisect


def panel_cost(data, cast, offset, rounded):
    def f(*p):
        dtype = np.float64 if rounded else cast
        return cast(data.evaluate(np.asarray(p, dtype=dtype), offset=offset))

    def g(*p):
        dtype = np.float64 if rounded else cast
        return data.evaluate(np.asarray(p, dtype=dtype), order=1).astype(cast)

    return f, g


def two_bin_cost(cast, n, k, m, l, a):
    def f(x, y):
        x, y = cast(x), cast(y)
        z = a * x + y
        return 2 * (
            k * np.logaddexp(0, -x)
            + (n - k) * np.logaddexp(0, x)
            + l * np.logaddexp(0, -z)
            + (m - l) * np.logaddexp(0, z)
        )

    def g(x, y):
        x, y = cast(x), cast(y)
        z = a * x + y
        dz = 2 * (m / (1 + np.exp(-z)) - l)
        dx = 2 * (n / (1 + np.exp(-x)) - k)
        return dx + a * dz, dz

    return f, g


def two_bin():
    reference = runpy.run_path(str(RESEARCH / "convex/two_bin.py"))["reference"]
    for single, bounded, gradient in itertools.product(
        (True, False), (True, False), (True, False)
    ):
        cast = np.float32 if single else np.float64
        n, k, m, l, a = map(cast, (40, 23, 32, 19, 0.5))

        f, g = two_bin_cost(cast, n, k, m, l, a)
        precision = 1e-7 if single else 0.0
        inf = math.inf
        bounds = [(-inf, inf), (0.0 if bounded else -inf, inf)]
        parent, profiles, _, _ = run(
            f,
            g if gradient else None,
            (0.0, 0.2),
            (0.2, 0.2),
            bounds,
            precision,
            1.0,
            (0,),
            None,
            1,
            True,
        )
        _, _, exact = reference(bounded)
        if not profiles:
            print(
                json.dumps(
                    {
                        "single": single,
                        "bounded": bounded,
                        "gradient": gradient,
                        "parent": parent,
                        "exact": list(map(float, exact)),
                        "no valid parent": True,
                    }
                )
            )
            continue
        _, lo, hi, calls = profiles[0]
        print(
            json.dumps(
                {
                    "single": single,
                    "bounded": bounded,
                    "gradient": gradient,
                    "parent": parent,
                    "lo": lo,
                    "hi": hi,
                    "calls": calls,
                    "exact": list(map(float, exact)),
                    "coord error": [
                        float(x[2] - float(y)) for x, y in zip((lo, hi), exact)
                    ],
                }
            )
        )


def oracle_class():
    path = RESEARCH / "convex/oracle.py"
    tree = ast.parse(path.read_text())
    tree.body = [
        node
        for node in tree.body
        if not (isinstance(node, ast.ImportFrom) and node.module == "scipy.optimize")
    ]
    namespace = {
        "brentq": lambda f, lo, hi, xtol: (
            bisect(f, lo, hi) if f(lo) <= 0 else bisect(lambda x: -f(x), lo, hi)
        )
    }
    exec(compile(tree, path, "exec"), namespace)  # noqa: S102 - extract local reference definitions only
    return namespace["Oracle"]


def panel(rounded):
    model = runpy.run_path(str(RESEARCH / "convex/models.py"))["model"]
    oracle_class_ = oracle_class()
    for kind, seed, bounded in itertools.product(
        ("binomial", "calibration"), range(2), (False, True)
    ):
        data = model(kind, seed, bounded)
        oracle = oracle_class_(data)
        refs = {
            (i, sign): oracle.endpoint(i, sign) for i in range(5) for sign in (-1, 1)
        }
        start = np.zeros(5)
        limits = [(-math.inf, math.inf)] * 5
        if bounded:
            index, lower = data.lower
            limits[index] = (lower, math.inf)
            start[index] = lower + 0.2
        for offset, single, gradient in itertools.product(
            (0, 1024, 4096), (True, False), (False, True)
        ):
            cast = np.float32 if single else np.float64

            f, g = panel_cost(data, cast, offset, rounded)
            key = (kind, seed, bounded, offset, gradient, single)
            parent, sides, _, _ = run(
                f,
                g if gradient else None,
                start,
                [0.2] * 5,
                limits,
                1e-7 if single else 0.0,
                1.0,
                range(5),
                None,
                1,
                True,
            )
            results = []
            for i, lo, hi, counts in sides:
                record = [i, counts]
                for sign, side in zip((-1, 1), (lo, hi), strict=True):
                    valid, at_limit, x = side
                    exact, clipped = refs[i, sign]
                    span = exact - oracle.minimum.point[i]
                    if abs(span) < 1e-8:
                        span = refs[i, -sign][0] - oracle.minimum.point[i]
                    lower, upper = limits[i]
                    feasible = lower - 1e-12 <= x <= upper + 1e-12
                    level = (
                        None
                        if not (valid and feasible)
                        else float(oracle.level({i: max(x, lower)}))
                    )
                    error = abs(x - exact) / abs(span)
                    record.append(
                        [valid, at_limit, x, clipped, exact, float(error), level]
                    )
                results.append(record)
            print(json.dumps([key, parent, results]))


def report(before, after):
    def load(path):
        result = {}
        with open(path) as file:
            for line in file:
                key, *entry = json.loads(line)
                result[tuple(key)] = entry
        return result

    base, new = load(before), load(after)
    assert base.keys() == new.keys()
    for single in (True, False):
        count = Counter()
        for key in base:
            if key[-1] != single:
                continue
            a, b = base[key], new[key]
            count["records changed"] += a != b
            count["parents"] += bool(a[0][0])
            assert a[0] == b[0]
            for (_, c1, *s1), (_, c2, *s2) in zip(a[1], b[1], strict=True):
                count["old calls"] += c1[0]
                count["new calls"] += c2[0]
                count["old gradient"] += c1[1]
                count["new gradient"] += c2[1]
                count["old nonfinite"] += c1[2]
                count["new nonfinite"] += c2[2]
                assert c1[0] == c1[-1] and c2[0] == c2[-1]
                for lo, hi in zip(s1, s2, strict=True):
                    count["old valid"] += lo[0]
                    count["new valid"] += hi[0]
                    if lo[0]:
                        assert lo == hi
                    elif hi[0]:
                        error = hi[5]
                        level = (
                            abs(hi[6] - 1.0) if hi[6] is not None and not hi[3] else 0.0
                        )
                        count["added wrong"] += (
                            max(error, level) > 0.03 or hi[1] != hi[3] or hi[6] is None
                        )
                        count["worst added coord"] = max(
                            count["worst added coord"], error
                        )
                        count["worst added level"] = max(
                            count["worst added level"], level
                        )
        print(single, dict(count))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--panel", action="store_true")
    parser.add_argument("--rounded", action="store_true")
    parser.add_argument("--compare", nargs=2)
    args = parser.parse_args()
    if args.compare:
        report(*args.compare)
    elif args.panel:
        panel(args.rounded)
    else:
        two_bin()


if __name__ == "__main__":
    main()
