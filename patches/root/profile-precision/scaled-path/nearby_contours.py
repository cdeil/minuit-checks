"""Exact-level contour check on the bounded two-bin model and nearby controls."""

import argparse
import itertools
import json
import math
import warnings
from collections import Counter

import numpy as np
from _trial import run
from likeness import bisect

TARGET = -2.0 * math.log(0.32)
N, M = 40, 32


def two_bin_cost(cast, n_, k_, m_, l_, a_, off_):
    def cost(x, y):
        x, y = cast(x), cast(y)
        z = a_ * x + y
        return off_ + 2 * (
            k_ * np.logaddexp(0, -x)
            + (n_ - k_) * np.logaddexp(0, x)
            + l_ * np.logaddexp(0, -z)
            + (m_ - l_) * np.logaddexp(0, z)
        )

    def derivative(x, y):
        x, y = cast(x), cast(y)
        z = a_ * x + y
        dz = 2 * (m_ / (1 + np.exp(-z)) - l_)
        dx = 2 * (n_ / (1 + np.exp(-x)) - k_)
        return dx + a_ * dz, dz

    return cost, derivative


def logit(counter, size):
    return math.log(counter / (size - counter))


def exact(x, y, k, l, a=0.5):
    z = a * x + y
    return 2.0 * (
        k * np.logaddexp(0.0, -x)
        + (N - k) * np.logaddexp(0.0, x)
        + l * np.logaddexp(0.0, -z)
        + (M - l) * np.logaddexp(0.0, z)
    )


def center(k, l, bound):
    x = logit(k, N)
    y = logit(l, M) - 0.5 * x
    if y >= bound:
        return x, y

    def derivative(x):
        z = 0.5 * x + bound
        return N / (1 + math.exp(-x)) - k + 0.5 * (M / (1 + math.exp(-z)) - l)

    return bisect(derivative, -20.0, 20.0), bound


def evaluate(nearby):
    region = (
        (
            [(23, 19), (23, 18), (22, 19), (24, 19)],
            [0.0, 0.05, 0.15, -math.inf],
            [0, 64, 1024, 4096],
            [True, False],
        )
        if nearby
        else ([(23, 19)], [0.0, -math.inf], [0], [True, False])
    )
    for (k, l), bound, offset, gradient in itertools.product(*region):
        minimum = exact(*center(k, l, bound), k, l)
        for single in (True, False):
            cast = np.float32 if single else np.float64
            n_, k_, m_, l_, a_, off_ = map(cast, (N, k, M, l, 0.5, offset))

            cost, derivative = two_bin_cost(cast, n_, k_, m_, l_, a_, off_)
            parent, minos, vertices, calls = run(
                cost,
                derivative if gradient else None,
                (0.0, 0.2),
                (0.2, 0.2),
                [(-math.inf, math.inf), (bound, math.inf)],
                1.0e-7 if single else 0.0,
                1.0,
                (0,),
                (0, 1),
                1,
                True,
                None,
                TARGET,
            )
            errors = [
                None
                if not (math.isfinite(x) and math.isfinite(y) and y >= bound - 1e-12)
                else float(abs((exact(x, y, k, l) - minimum) / TARGET - 1.0))
                for x, y in vertices
            ]
            key = (
                k,
                l,
                bound if math.isfinite(bound) else "free",
                offset,
                gradient,
                single,
            )
            complete = (
                len(vertices) == 8
                and len(set(map(tuple, vertices))) == 8
                and all(e is not None for e in errors)
            )
            print(json.dumps([key, parent, minos, vertices, calls, errors, complete]))


def report(before, after):
    def load(path):
        with open(path) as file:
            return {tuple(key): row for key, *row in map(json.loads, file)}

    a, b = load(before), load(after)
    assert a.keys() == b.keys()
    for single in (True, False):
        count = Counter()
        for key in a:
            if key[-1] != single:
                continue
            p, q = a[key], b[key]
            assert p[0] == q[0]
            count["records changed"] += p != q
            count["valid parents"] += p[0][0]
            for label, row in (("base", p), ("candidate", q)):
                count[label, "complete"] += row[-1]
                count[label, "contour FCN"] += row[3][0]
                count[label, "contour grad"] += row[3][1]
                count[label, "contour nonfinite"] += row[3][2]
                count[label, "contour FCN mismatch"] += row[3][0] != row[3][-1]
                if row[-1]:
                    count[label, "worst contour"] = max(
                        count[label, "worst contour"], max(row[-2])
                    )
                    count[label, "wrong contours"] += max(row[-2]) > 0.03
            count["lost"] += p[-1] and not q[-1]
            count["changed complete"] += p[-1] and q[-1] and p[2] != q[2]
            if q[-1] and not p[-1]:
                count["added"] += 1
                count["worst new contour"] = max(count["worst new contour"], max(q[-2]))
                count["wrong new contours"] += max(q[-2]) > 0.03
        print(single, dict(count))

    for variant, data in (("base", a), ("candidate", b)):
        details = data[(23, 19, 0.0, 0, True, True)]
        print(
            variant,
            "exact witness",
            "minos",
            details[1],
            "vertices",
            len(details[2]),
            "contour calls",
            details[3],
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nearby", action="store_true")
    parser.add_argument("--compare", nargs=2)
    args = parser.parse_args()
    warnings.simplefilter("ignore", RuntimeWarning)
    if args.compare:
        report(*args.compare)
    else:
        evaluate(args.nearby)


if __name__ == "__main__":
    main()
