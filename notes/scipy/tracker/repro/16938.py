"""Implicit Euler for the harmonic oscillator (linear 2x2 problem): hybr with and without Jacobian."""
import numpy as np, scipy
from scipy import optimize as op
print("scipy", scipy.__version__)
def vector_field(x):
    return np.array([x[1], -x[0]])
def residual(x, x0, h):
    return x - x0 - h*vector_field(x)
def jacobian(x, x0, h):
    return np.eye(2) - h*np.array([[0, 1], [-1, 0]])
h = 0.1
x0 = np.array([1., 0.])
exact = np.linalg.solve(jacobian(x0, x0, h), x0)
for name, jac in [("no Jacobian", None), ("exact Jacobian", jacobian)]:
    r = op.root(residual, x0, args=(x0, h), jac=jac, method="hybr")
    R = np.array([[r.r[0], r.r[1]], [0, r.r[2]]])
    print(name, "| success", r.success, "status", r.status, "nfev", r.nfev,
          "| error of x", np.abs(r.x - exact).max(), "| Q R =", (r.fjac.T @ R).round(6).tolist())
rng = np.random.default_rng(1)
S = rng.normal(size=(2000, 2))
for name, jac in [("no Jacobian", None), ("exact Jacobian", jacobian)]:
    bad, err = 0, 0.
    for s in S:
        r = op.root(residual, s, args=(s, h), jac=jac, method="hybr")
        if not r.success:
            bad += 1
            err = max(err, np.abs(r.x - np.linalg.solve(jacobian(s, s, h), s)).max())
    print("2000 random states,", name, "| failures", bad, "| largest error of x among them", err)
