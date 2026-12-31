"""Measure post-SciPy HESSE accuracy across convex nonlinear scales."""

import math
import warnings
from argparse import ArgumentParser

import numpy as np
from iminuit import Minuit


def evaluate(rng, index, combined=False):
    # Both functions have curvature 2 / sigma**2 at their minimum.
    width = 10 ** rng.uniform(-12, 0)
    fraction = rng.uniform(0.01, 0.99)
    center = rng.choice([0.0, -0.5, 1, 1e4]) * width
    limits = center - fraction * width, center + (1 - fraction) * width
    sigma = 10 ** rng.uniform(-3, 1) * width
    transition = 10 ** rng.uniform(-7, 1) * width / sigma
    step = 10 ** rng.uniform(-5, 0) * width
    offset = rng.choice([0.0, 1.0, 1e6])
    if combined:
        transition2 = 10 ** rng.uniform(-5, 1) * width / sigma
        background = 10 ** rng.uniform(-5, -0.5)

        def value(z):
            return (
                background * z * z
                + 2 * (1 - background) * z * z / (math.hypot(1, z / transition) + 1)
                + z * z * (z / transition2) ** 2
            )

        def slope(z):
            return (
                2 * background * z
                + 2 * (1 - background) * z / math.hypot(1, z / transition)
                + 4 * z * (z / transition2) ** 2
            )
    elif index % 2:

        def value(z):
            return z * z * (1 + (z / transition) ** 2)

        def slope(z):
            return 2 * z * (1 + 2 * (z / transition) ** 2)
    else:

        def value(z):
            return 0.01 * z * z + 1.98 * z * z / (math.hypot(1, z / transition) + 1)

        def slope(z):
            return 0.02 * z + 1.98 * z / math.hypot(1, z / transition)

    def cost(x):
        return offset + value((x - center) / sigma)

    def grad(x):
        return [slope((x - center) / sigma) / sigma]

    fit = Minuit(cost, center, grad=grad)
    fit.limits[0] = limits
    fit.errors[0] = step
    fit.strategy = 1 + (index // 2) % 2
    try:
        fit.scipy()
    except (ValueError, RuntimeError) as err:
        return type(err).__name__, False, False, math.nan, math.nan, fit.nfcn
    drift = abs(fit.values[0] - center) / sigma
    if fit.covariance is None:
        return "miss", fit.valid, fit.accurate, math.nan, drift, fit.nfcn
    error = abs(math.sqrt(fit.covariance[0, 0]) / sigma - 1)
    good = fit.valid and fit.accurate and error < 0.02 and drift < 1e-6
    return "pass" if good else "miss", fit.valid, fit.accurate, error, drift, fit.nfcn


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=128715)
    parser.add_argument("--count", type=int, default=16000)
    parser.add_argument("--combined", action="store_true")
    args = parser.parse_args()
    rng = np.random.default_rng(args.seed)
    print("outcome valid accurate relative_error drift calls index")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for index in range(args.count):
            print(*evaluate(rng, index, args.combined), index)


if __name__ == "__main__":
    main()
