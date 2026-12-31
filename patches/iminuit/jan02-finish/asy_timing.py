"""Time per call of the ASY cost and gradient, minimum of 7 repeats in microseconds."""

import timeit

import numpy as np

from iminuit.cost import Template

rng = np.random.default_rng(1)
print("bins | value | gradient")
for nbin in (5, 20, 100, 1000, 100_000):
    x = np.linspace(0, 1, nbin + 1)
    t = rng.uniform(50, 150, nbin)
    n = rng.poisson(100, nbin)
    for size in (1, 1e10):
        c = Template(n, x, [t * size, t[::-1] * size], method="asy")
        a = (40.0 * nbin, 60.0 * nbin)
        k = max(1, 200_000 // (nbin + 1000))
        row = [min(timeit.repeat(lambda: f(*a), number=k, repeat=7)) / k * 1e6
               for f in (c, c.grad)]
        print(nbin, f"{size:.0e}", *(f"{r:.1f}" for r in row), sep=" | ")
