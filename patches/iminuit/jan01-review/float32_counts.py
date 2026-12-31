"""Binned fits with float32 counts and a float64 model. Pass 'nonumba' to block Numba."""

import sys

if "nonumba" in sys.argv:
    sys.modules["numba"] = None

import numpy as np
from scipy.stats import norm

from iminuit import Minuit
from iminuit.cost import BinnedNLL, ExtendedBinnedNLL, poisson_chi2

print("one bin, cost at mu = n (1 + d) minus exact, d just below and above the switch at 1e-3")
for n in (1e4, 1e6, 1.2345e7):
    a = np.array([n], dtype=np.float32)
    row = []
    for d in (9.99e-4, 1.001e-3):
        mu = np.array([n * (1 + d)])
        exact = 2 * n * (d - np.log1p(d))
        row.append(poisson_chi2(a, mu) - exact)
    print(f"{n:g}: {row[0]:.3g} {row[1]:.3g}")

xe = np.linspace(-3, 3, 31)
print("cost | counts | dtype | grad | valid | mu | error | sigma | error | nfcn")
for total in (1e6, 1e7, 1e8):
    n = np.random.default_rng(1).poisson(total * np.diff(norm.cdf(xe)))
    for dtype in (np.float64, np.float32):
        for cls in (ExtendedBinnedNLL, BinnedNLL):

            def cdf(x, mu, s):
                return norm.cdf(x, mu, s)

            def grad(x, mu, s):
                z = (x - mu) / s
                return np.array([-norm.pdf(z) / s, -z * norm.pdf(z) / s])

            f = total if cls is ExtendedBinnedNLL else 1.0
            for use in (False, True):
                c = cls(
                    n.astype(dtype), xe,
                    lambda x, mu, s: f * cdf(x, mu, s),
                    grad=lambda x, mu, s: f * grad(x, mu, s),
                )
                m = Minuit(c, 0.1, 1.1, grad=use)
                m.limits[1] = (0.1, 5)
                m.migrad()
                m.hesse()
                v, e = m.values, m.errors
                print(cls.__name__, f"{total:g}", dtype.__name__, use, m.valid,
                      f"{v[0]:.3e}", f"{e[0]:.3e}", f"{v[1]:.7f}", f"{e[1]:.3e}", m.nfcn, sep=" | ")
