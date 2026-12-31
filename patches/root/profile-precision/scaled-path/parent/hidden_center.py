"""Smooth one-dimensional hidden parent minimum with an exact oracle."""

import argparse
import json
import math
from functools import partial

import numpy as np
from _polish import run
from model import local
from scipy.optimize import brentq


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=64)
    args = parser.parse_args()
    up = 1.0
    a = 0.075
    width = 0.009
    depth = 0.012
    for i in range(args.count):
        rng = np.random.default_rng(i)
        cubic = rng.uniform(0.06, 0.16)
        start = (rng.uniform(-1.1, -0.5), rng.uniform(0.4, 1.1))

        def delta(x, cubic=cubic):
            return (
                x * x
                + cubic * x**3 / (1 + x * x)
                - depth * math.exp(-0.5 * ((x - a) / width) ** 2)
            )

        def derivative(x, cubic=cubic):
            return (
                2 * x
                + cubic * x * x * (3 + x * x) / (1 + x * x) ** 2
                + depth * math.exp(-0.5 * ((x - a) / width) ** 2) * (x - a) / width**2
            )

        truth = brentq(derivative, a - width, a + width)
        minimum = delta(truth)
        left = brentq(lambda x, minimum=minimum: delta(x) - minimum - up, -2.0, -0.5)
        right = brentq(lambda x, minimum=minimum: delta(x) - minimum - up, 0.5, 2.0)

        def f(x, y):
            return float(np.float32(4096 + delta(x) + y * y))

        p, sides, contour, _, detail = run(
            f,
            None,
            start,
            (0.02, 0.02),
            ((-math.inf, math.inf),) * 2,
            1e-7,
            up,
            (0, 1),
            (0, 1),
            1,
            True,
            None,
            -2 * math.log(0.32),
            "model-calibrated",
            240,
            partial(local, full=True, calibrated=True),
        )
        if detail[1] == "adopted" and all(side[0] for side in sides[0][1:3]):
            e1 = (sides[0][1][2] - p[4][0] - (left - truth)) / (left - truth)
            e2 = (sides[0][2][2] - p[4][0] - (right - truth)) / (right - truth)
            if min(abs(e1), abs(e2)) <= 0.03:
                continue
            print(
                json.dumps(
                    {
                        "seed": i,
                        "start": start,
                        "cubic": cubic,
                        "oracle": (truth, left, right),
                        "signed_relative_errors": (e1, e2),
                        "fit": p,
                        "sides": sides,
                        "contour": contour,
                        "detail": detail,
                    }
                )
            )
            return
    raise RuntimeError("No adopted false parent found")


if __name__ == "__main__":
    main()
