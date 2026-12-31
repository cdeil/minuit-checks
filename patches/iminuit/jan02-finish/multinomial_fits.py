"""BinnedNLL shape fits with growing counts. Pass 'nonumba' to block Numba."""

import sys
import warnings

if "nonumba" in sys.argv:
    sys.modules["numba"] = None
import numpy as np
from scipy.stats import norm

from iminuit import Minuit
from iminuit.cost import BinnedNLL

warnings.simplefilter("ignore")
x = np.linspace(-9, 9, 51)


def cdf(x, mu, s):
    return norm.cdf(x, mu, s)


def grad(x, mu, s):
    z = (x - mu) / s
    return np.array([-norm.pdf(z) / s, -z * norm.pdf(z) / s])


print("events | grad | valid of 40 | right errors | right values | median calls")
for exponent in (6, 9, 10, 11, 12, 13, 14, 15):
    for use in (False, True):
        rng = np.random.default_rng(7)
        size, count, calls = 10**exponent, np.zeros(3, dtype=int), []
        for _ in range(40):
            p = np.diff(norm.cdf(x))
            n = np.round(size * p + rng.normal(size=50) * np.sqrt(size * p))
            c = BinnedNLL(np.maximum(n, 0), x, cdf, grad=grad if use else None)
            m = Minuit(c, mu=0.1, s=1.1, grad=use)
            m.limits["s"] = (0.1, 5)
            m.migrad()
            m.hesse()
            # expected: mean and width of the binned data, up to the bin width
            err = np.array([1, 0.5**0.5]) * size**-0.5
            count += (m.valid, np.allclose(m.errors, err, rtol=0.05),
                      np.all(np.abs(np.array(m.values) - (0, 1)) < 5 * err))
            calls.append(m.nfcn)
        print(f"1e{exponent}", use, *count, int(np.median(calls)), sep=" | ")
