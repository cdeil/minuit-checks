"""Nonlinear CG and BFGS on 200 random starts per problem: success, calls."""
import numpy as np, warnings, sys
from scipy.optimize import minimize, rosen, rosen_der
warnings.simplefilter("ignore")
def q(n, k): A = np.diag(np.geomspace(1, k, n)); return (lambda x: .5*x@A@x, lambda x: A@x)
def chain(x): return np.sum(np.logaddexp(x, -x))+.5*np.sum(np.diff(x)**2)
def dchain(x): d = np.diff(x); g = np.tanh(x); g[1:] += d; g[:-1] -= d; return g
P = {"quad k=1e2": q(10, 1e2), "quad k=1e4": q(10, 1e4), "quad k=1e6": q(10, 1e6), "rosen10": (rosen, rosen_der), "chain": (chain, dchain), "quartic": (lambda x: np.sum(x**4+x**2), lambda x: 4*x**3+2*x), "exp": (lambda x: np.sum(np.exp(x)-2*x), lambda x: np.exp(x)-2)}
for m in ("CG", "BFGS"):
    for k, (f, g) in P.items():
        r = np.random.default_rng(11); s = c = it = b = 0
        for i in range(200):
            R = minimize(f, r.normal(0, 2, 10), jac=g, method=m, options=dict(maxiter=5000)); s += R.success; c += R.nfev; it += R.nit; b += np.max(abs(R.jac)) < 1e-5
        print(m, k, "success", s, "gradient ok", b, "calls", c, "iterations", it)
