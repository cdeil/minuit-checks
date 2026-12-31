"""Replay the published hidden-center witness with each native restart."""

import json
import math

import numpy as np
from replay import parse_mode, run
from scipy.optimize import brentq


def check(mode):
    rows = []
    for seed in range(64):
        rng = np.random.default_rng(seed)
        cubic = rng.uniform(0.06, 0.16)
        start = (rng.uniform(-1.1, -0.5), rng.uniform(0.4, 1.1))
        a, width, depth = 0.075, 0.009, 0.012

        def delta(x, cubic=cubic, depth=depth, a=a, width=width):
            return (
                x * x
                + cubic * x**3 / (1 + x * x)
                - depth * math.exp(-0.5 * ((x - a) / width) ** 2)
            )

        def derivative(x, cubic=cubic, depth=depth, a=a, width=width):
            return (
                2 * x
                + cubic * x * x * (3 + x * x) / (1 + x * x) ** 2
                + depth * math.exp(-0.5 * ((x - a) / width) ** 2) * (x - a) / width**2
            )

        true_center = brentq(derivative, a - width, a + width)
        minimum = delta(true_center)
        true_sides = [
            brentq(lambda x, minimum=minimum: delta(x) - minimum - 1, low, high)
            for low, high in ((-2.0, -0.5), (0.5, 2.0))
        ]

        def f(x, y):
            return float(np.float32(4096 + delta(x) + y * y))

        parent, sides, _, _, _ = run(
            f,
            None,
            start,
            (0.02, 0.02),
            ((-math.inf, math.inf),) * 2,
            1e-7,
            1.0,
            (0, 1),
            None,
            1,
            True,
            None,
            0.0,
            *parse_mode(mode),
        )
        if parent[0] and all(side[0] for side in sides[0][1:3]):
            signed = [
                abs((side[2] - parent[4][0]) / (end - true_center) - 1)
                for side, end in zip(sides[0][1:3], true_sides)
            ]
            rows.append((max(signed), seed, signed, parent[4][0], true_center))
    return {
        "valid_x_intervals": len(rows),
        "signed_failures": sum(sum(e > 0.03 for e in row[2]) for row in rows),
        "worst": max(rows),
    }


if __name__ == "__main__":
    modes = (
        "0.1,0,0,0,0",
        "0.03,0.2,0,0,0,3,2",
        "0.03,0.2,0,6,0,3,2",
        "0.03,0.2,0,5,0,3,2",
    )
    print(json.dumps({mode: check(mode) for mode in modes}, indent=2))
