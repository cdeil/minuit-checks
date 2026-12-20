# /// script
# requires-python = ">=3.13"
# dependencies = ["iminuit==2.33.0", "numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Change one coordinate of a correlated quadratic. Check the fit in original units."""

import sys
from collections import Counter
from itertools import product
from math import floor, log10, nan

import numpy as np
from iminuit import Minuit

# x is in units of flux, y is the spectral index. rho = -0.8.
COV = np.array([[0.01, -0.016], [-0.016, 0.04]])
TARGET = np.array([1.5, 2.0])
Q = np.linalg.inv(COV)
MODES = ("raw", "power", "step", "center", "both", "local")
BOX = {"free": (None, None), "positive": (0, None), "box": (0, 4), "wide": (0, 1e9)}


def fit(unit, offset, box, start, step, derivative, mode):
    # Physical coordinate X = unit * (offset + x). The callback receives z.
    # X = origin + scale * z. The second parameter y is unchanged.
    initial = unit * (offset + start)
    origin = initial if mode in ("center", "both", "local") else 0
    scale = 1.0
    if mode == "power" and initial != 0:
        scale = 10.0 ** floor(log10(abs(initial)))
    if mode in ("step", "both", "local"):
        scale = step * unit

    def z(x):
        return None if x is None else (unit * (offset + x) - origin) / scale

    def x(z):
        if mode == "local":
            # Requires changing the model. The adapter alone cannot do this.
            return (origin / unit - offset) + (scale / unit) * z
        return (origin + scale * z) / unit - offset

    jac = np.array([scale / unit, 1.0])

    def cost(z, y):
        d = np.array([x(z), y]) - TARGET
        return float(d @ Q @ d)

    def grad(z, y):
        return jac * (2 * Q @ (np.array([x(z), y]) - TARGET))

    def hessian(z, y):
        return jac[:, None] * (2 * Q) * jac[None, :]

    kwargs = {}
    if derivative != "numeric":
        kwargs["grad"] = grad
    if derivative == "hessian":
        kwargs["hessian"] = hessian
    m = Minuit(cost, z(start), 2.3, **kwargs)
    m.errors = step * unit / scale, 0.2
    m.limits[0] = tuple(z(v) for v in BOX[box])
    m.migrad(ncall=1000)
    value = x(m.values[0])
    excess = cost(*m.values)
    minimum = m.valid and 0 <= excess <= 0.01
    accurate, profile, valid_interval = False, False, False
    cov_error, lower, upper = nan, nan, nan
    bad_cov = False
    if minimum:
        m.hesse()
        if m.covariance is not None:
            cov = np.asarray(m.covariance) * jac[:, None] * jac[None, :]
            cov_error = np.max(np.abs(cov / COV - 1))
            accurate = m.accurate and cov_error <= 0.02
            bad_cov = m.accurate and not accurate
        if m.valid:
            m.minos(0, ncall=1000)
            e = m.merrors[0]
            lower, upper = x(m.values[0] + e.lower), x(m.values[0] + e.upper)
            valid_interval = e.is_valid
            profile = (
                valid_interval
                and abs(lower - 1.4) <= 0.002
                and abs(upper - 1.6) <= 0.002
            )
    passed = minimum and accurate and profile
    return (
        minimum,
        accurate,
        profile,
        passed,
        valid_interval and not profile,
        bad_cov,
    ), (value, excess, cov_error, lower, upper)


def main():
    scores = {}
    for case in product(
        (1e-16, 1e-12, 1.0, 1e12),
        (0.0, 1e8),
        BOX,
        (0.0, 0.3, 1.5),
        (1e-7, 1e-3, 0.1, 10.0, 1e5),
        ("numeric", "grad", "hessian"),
    ):
        for mode in MODES:
            result, numbers = fit(*case, mode)
            scores[case, mode] = result
            if "--rows" in sys.argv:
                print("trial", *case, mode, *map(int, result), *numbers, sep="\t")
    for mode in MODES:
        s = Counter()
        for (case, method), (
            minimum,
            accurate,
            profile,
            passed,
            bad,
            bad_cov,
        ) in scores.items():
            if method == mode:
                original = scores[case, "raw"][3]
                s.update(
                    n=1,
                    minimum=int(minimum),
                    covariance=int(accurate),
                    interval=int(profile),
                    all=int(passed),
                    lost=int(original and not passed),
                    gained=int(passed and not original),
                    bad_interval=int(bad),
                    bad_cov=int(bad_cov),
                )
        print(mode, dict(s))


if __name__ == "__main__":
    main()
