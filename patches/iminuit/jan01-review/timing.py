"""Microseconds per call (best of repeats). Pass 'nonumba' to block Numba."""

import sys
import timeit
import warnings

if "nonumba" in sys.argv:
    sys.modules["numba"] = None
warnings.simplefilter("ignore")

import numpy as np
from scipy.stats import norm

from iminuit.cost import (
    BinnedNLL, ExtendedBinnedNLL, LeastSquares, NormalConstraint, Template, UnbinnedNLL,
)

rng = np.random.default_rng(1)


def best(f):
    f()
    k = max(1, int(0.01 / max(timeit.timeit(f, number=3) / 3, 1e-7)))
    return 1e6 * min(timeit.repeat(f, number=k, repeat=9)) / k


def scaled(y):
    return lambda _, a: a * y


def constant(y):
    return lambda _, a: y


cases = {}
for size in (20, 1000, 100000):
    x = np.linspace(-3, 3, size + 1)
    cdf = norm.cdf(x)
    pdf = -norm.pdf(x)
    n = rng.poisson(1e3 * size * np.diff(cdf)).astype(float)

    model, grad = scaled(cdf), constant(cdf[None])
    args = {"BinnedNLL": (1.0,), "ExtendedBinnedNLL": (1e3 * size,)}
    for cls in (BinnedNLL, ExtendedBinnedNLL):
        cases[f"{cls.__name__} {size}"] = cls(n, x, model, grad=grad), args[cls.__name__]
    c = BinnedNLL(n, x, model, grad=grad)
    c.mask = np.arange(size) < size // 2
    cases[f"BinnedNLL masked {size}"] = c, (1.0,)
    t = [1e6 * np.diff(cdf), np.full(size, 100.0)]
    for method in ("da", "asy"):
        cases[f"Template {method} {size}"] = Template(n, x, t, method=method), (1e3 * size, 10.0)
    w = np.column_stack([2 * n, 4 * n])
    cases[f"Template da weighted {size}"] = Template(w, x, t), (2e3 * size, 10.0)
    f, g = norm.pdf(x), pdf[None]
    cases[f"UnbinnedNLL {size}"] = UnbinnedNLL(x, constant(f), grad=constant(g)), (1.0,)
    cases[f"soft_l1 {size}"] = LeastSquares(
        x, x, 1.0, scaled(x), grad=constant(x[None]), loss="soft_l1"
    ), (1.1,)
for k in (1, 10):
    cases[f"NormalConstraint diagonal {k}"] = NormalConstraint([f"a{i}" for i in range(k)], np.zeros(k), np.ones(k)), (1.0,) * k
    cases[f"NormalConstraint dense {k}"] = NormalConstraint([f"a{i}" for i in range(k)], np.zeros(k), np.eye(k)), (1.0,) * k
for name, (c, a) in cases.items():
    print(f"{name}\t{best(lambda: c(*a)):.2f}\t{best(lambda: c.grad(*a)):.2f}")
