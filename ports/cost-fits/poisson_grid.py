"""Exercise the end-to-end one-bin Poisson regression over nearby inputs."""

import argparse
import csv
import itertools
import sys
import warnings

import numpy as np
from iminuit import Minuit, cost

COUNTS = (10**6, 10**8, 10**10, 3 * 10**10, 10**12, 10**14)
STARTS = (-10.0, -3.2, -1.0, -0.5, 0.0, 0.5, 1.0, 3.2, 10.0)


def model(observed):
    scale = np.sqrt(observed)

    def cdf(x, q):
        return (observed + scale * q) * x

    def grad(x, q):
        return (scale * x)[None, :]

    return cost.ExtendedBinnedNLL([observed], [0, 1], cdf, grad=grad)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backend", choices=("numpy", "numba"))
    parser.add_argument("--expect-pass", action="store_true")
    args = parser.parse_args()
    writer = csv.writer(sys.stdout)
    writer.writerow(
        (
            "count",
            "gradient",
            "start",
            "migrad_valid",
            "hesse_valid",
            "accurate",
            "estimate",
            "sigma",
            "meets_target",
        )
    )
    failed = 0
    for observed, use_grad, start in itertools.product(COUNTS, (False, True), STARTS):
        likelihood = model(observed)
        fit = Minuit(likelihood, q=start, grad=use_grad)
        fit.print_level = -1
        fit.migrad()
        migrad_valid = fit.valid
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", "^Hesse invalidated the previous minimum")
            fit.hesse()
        estimate, sigma = fit.values["q"], fit.errors["q"]
        passes = (
            migrad_valid
            and fit.valid
            and fit.accurate
            and abs(estimate) < 1e-2
            and abs(sigma - 1) < 0.01
        )
        writer.writerow(
            (
                observed,
                use_grad,
                start,
                migrad_valid,
                fit.valid,
                fit.accurate,
                estimate,
                sigma,
                passes,
            )
        )
        failed += not passes
    active = bool(getattr(getattr(cost, "_poisson_chi2_nb", None), "signatures", ()))
    assert active == (args.backend == "numba"), args.backend
    if args.expect_pass:
        assert failed == 0, f"{failed} grid cases failed"


if __name__ == "__main__":
    main()
