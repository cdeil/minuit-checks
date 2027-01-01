"""trust-constr: a NaN trial value repeats the same step until maxiter.

Poisson fit of a straight line; the log-likelihood is NaN for negative rates.
uv run --isolated --no-project --with "scipy==1.18.1" python repro_trust_nan.py
"""
import numpy as np
import scipy
from scipy.optimize import minimize

np.seterr(invalid="ignore")
z, counts = np.linspace(-1, 1, 5), np.array([12, 9, 7, 10, 11])


def fun(p, bad):
    rate = p[0] + p[1] * z
    return np.sum(rate - counts * np.log(rate)) if rate.min() > 0 else bad


def jac(p, bad):
    d = 1 - counts / (p[0] + p[1] * z)
    return np.array([d.sum(), d @ z])


print("SciPy", scipy.__version__, " solution [9.8, -0.1766]")
for bad in (np.nan, np.inf):
    r = minimize(fun, [30, 0], args=(bad,), jac=jac, method="trust-constr")
    print(f"outside {bad}: x {r.x}, success {r.success}, nit {r.nit}, nfev {r.nfev}, "
          f"tr_radius {r.tr_radius:.1e}")
