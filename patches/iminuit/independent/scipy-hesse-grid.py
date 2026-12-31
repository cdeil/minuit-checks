"""Measure post-SciPy HESSE errors on exact one-parameter quadratics."""

import argparse
from itertools import product
from math import nan
import warnings

from iminuit import Minuit


def evaluate(strategy, sigma, center, offset, step, left, right):
    def objective(x):
        return offset + ((x - center) / sigma) ** 2

    def gradient(x):
        return [2 * (x - center) / sigma**2]

    fit = Minuit(objective, x=center, grad=gradient)
    fit.errors["x"] = step * sigma
    fit.limits["x"] = (center - left * sigma, None if right is None else center + right * sigma)
    fit.strategy = strategy
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            fit.scipy(method="L-BFGS-B")
    except (ValueError, RuntimeError) as err:
        return type(err).__name__, False, False, nan
    if fit.covariance is None:
        return "miss", fit.valid, fit.accurate, nan
    error = abs(fit.covariance[0, 0] ** 0.5 / sigma - 1)
    outcome = "pass" if fit.valid and fit.accurate and error < 0.02 else "miss"
    return outcome, fit.valid, fit.accurate, error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--grid", action="store_true", help="print the 1,728-case grid")
    args = parser.parse_args()
    print("outcome valid accurate relative_error strategy sigma center offset step left right")
    if args.grid:
        settings = product(
            (1, 2),
            (1e-4, 1, 1e4),
            (0, 1, 1e4),
            (0, 1, 1e6),
            (1e-6, 1e-2, 1, 100),
            (0.01, 1),
            (0.25, 1, 10, None),
        )
    else:
        settings = [(1, 1e4, 0, 1e6, 1, 0.01, 10)]
    for case in settings:
        print(*evaluate(*case), *case)


if __name__ == "__main__":
    main()
