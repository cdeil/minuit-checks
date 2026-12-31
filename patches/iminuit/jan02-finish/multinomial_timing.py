"""Microseconds per call of multinomial_chi2 and its gradient. 'nonumba' blocks Numba."""

import sys
import timeit

if "nonumba" in sys.argv:
    sys.modules["numba"] = None
import numpy as np

from iminuit.cost import _multinomial_chi2_grad, multinomial_chi2

rng = np.random.default_rng(1)
for size in (20, 1000, 100_000):
    for label, scale in (("near", 1e8), ("far", 1e2)):
        mu = scale * rng.uniform(0.5, 1.5, size)
        n = rng.poisson(mu).astype(float)
        g = rng.normal(size=(2, size))
        k = max(1, 200_000 // (size + 1000))
        row = [min(timeit.repeat(f, number=k, repeat=9)) / k * 1e6 for f in (
            lambda: multinomial_chi2(n, mu), lambda: _multinomial_chi2_grad(n, mu, g))]
        print(size, label, *(f"{r:.1f}" for r in row), sep=" | ")
