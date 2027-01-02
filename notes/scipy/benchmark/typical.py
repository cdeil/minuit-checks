"""Typical fits in particle physics, written as a user of iminuit would write them."""

import numpy as np
from families import Fit
from iminuit import Minuit, cost
from scipy.special import ndtr

CASES = [
    ("least squares", 10), ("least squares", 100), ("least squares", 1000), ("least squares", 10000),
    ("binned likelihood", 200), ("binned likelihood", 10000), ("unbinned likelihood", 1000), ("unbinned likelihood", 100000),
]  # fmt: skip


def line_gauss(x, c, k, a, m, s):
    return c + k * x + a * np.exp(-0.5 * ((x - m) / s) ** 2)


def cdf(x, ns, nb, m, s, tau):
    peak = (ndtr((x - m) / s) - ndtr(-m / s)) / (ndtr((10 - m) / s) - ndtr(-m / s))
    return ns * peak + nb * np.expm1(-x / tau) / np.expm1(-10 / tau)


def pdf(x, f, m, s, tau):
    peak = np.exp(-0.5 * ((x - m) / s) ** 2) / (2.5066282746310002 * s * (ndtr((10 - m) / s) - ndtr(-m / s)))
    return f * peak - (1 - f) * np.exp(-x / tau) / (tau * np.expm1(-10 / tau))


def make(kind, size, seed, limits):
    rng = np.random.default_rng([seed, size, 13])
    r = None
    if kind == "least squares":
        truth = np.array([3, 0.2, 10, 5, 1.0])
        x = np.linspace(0, 10, size)
        y = line_gauss(x, *truth) + rng.normal(0, 1, size)
        c = cost.LeastSquares(x, y, 1.0, line_gauss)
        r = lambda p: line_gauss(x, *p) - y  # noqa: E731
        lim = [(None, None), (None, None), (0, None), (0, 10), (0.1, 5)]
    elif kind == "binned likelihood":
        truth = np.array([0.3 * size, 0.7 * size, 5, 0.5, 4])
        xe = np.linspace(0, 10, 51)
        n = rng.poisson(np.diff(cdf(xe, *truth)))
        c = cost.ExtendedBinnedNLL(n, xe, cdf)
        logn = np.log(np.maximum(n, 1))

        def r(p):
            mu = np.maximum(np.diff(cdf(xe, *p)), 1e-300)
            return np.copysign(np.sqrt(np.maximum(2 * (mu - n + n * (logn - np.log(mu))), 0)), mu - n)

        lim = [(0, None), (0, None), (0, 10), (0.05, 5), (0.1, 100)]
    else:
        truth = np.array([0.3, 5, 0.5, 4])
        grid = np.linspace(0, 10, 10001)
        t = cdf(grid, 0.3, 0.7, *truth[1:])
        c = cost.UnbinnedNLL(np.interp(rng.random(size), t, grid), pdf)
        lim = [(0, 1), (0, 10), (0.05, 5), (0.1, 100)]
    x0 = truth * (1 + rng.uniform(-0.2, 0.2, len(truth)))
    best = Minuit(c, *truth)
    best.limits = lim
    best.strategy, best.tol = 2, 1e-4
    best.migrad()
    best.hesse()
    fit = Fit(lambda p: float(c(*p)), x0, r=r, ref=best.fval, xref=np.array(best.values), err=np.array(best.errors))
    if limits:
        fit.lo = np.array([-np.inf if a is None else a for a, _ in lim])
        fit.hi = np.array([np.inf if b is None else b for _, b in lim])
    return fit
