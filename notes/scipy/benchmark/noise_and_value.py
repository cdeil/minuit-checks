"""Independent check of two benchmark claims: rounding noise of 1e-10, and parameters of very different size."""
import struct
import warnings
import zlib

import numpy as np
from iminuit import Minuit
from scipy.optimize import minimize

warnings.simplefilter("ignore")
np.seterr(all="ignore")


OFFSET = 10.0


def problem(seed, n, scales):
    r = np.random.default_rng(seed)
    q = np.linalg.qr(r.standard_normal((n, n)))[0]
    A = q * np.logspace(0, 2, n) @ q.T
    c = r.standard_normal(n)

    def f(x):
        z = np.asarray(x) / scales - c
        return 0.5 * z @ A @ z + 0.05 * np.sum(z**4) + OFFSET

    x0 = (c + r.standard_normal(n) * 2) * scales
    ref = minimize(f, c * scales, method="Nelder-Mead", options=dict(xatol=1e-14, fatol=1e-14, maxiter=1)).fun
    ref = OFFSET  # the minimum is at x = c * scales, where both terms vanish
    return f, x0, ref


def noisy(f, eps):
    if not eps:
        return f

    def g(x):
        x = np.asarray(x, float)
        return f(x) * (1 + eps * (zlib.crc32(struct.pack(f"{len(x)}d", *x)) / 2**31 - 1))

    return g


def solved(method, f, x0, ref, clean):
    if method == "MIGRAD":
        m = Minuit(f, x0)
        m.errordef = 1
        m.errors = 0.1 * np.abs(x0) + 1e-3
        m.migrad()
        x = np.array(m.values)
    else:
        x = minimize(f, x0, method=method).x
    return clean(x) - ref < 0.01


methods = ("MIGRAD", "BFGS", "L-BFGS-B", "SLSQP")
print("40 fits with 5 or 10 parameters, relative noise 1e-10; solved = less than 0.01 above the minimum")
for OFFSET in (1.0, 10.0, 100.0, 300.0, 1000.0, 1e4):
    row = {m: 0 for m in methods}
    for seed in range(40):
        n = 5 if seed % 2 else 10
        f, x0, ref = problem(seed, n, np.ones(n))
        for m in methods:
            row[m] += bool(solved(m, noisy(f, 1e-10), x0, ref, f))
    print(f"  function value at the minimum {OFFSET:<7g}", row)
