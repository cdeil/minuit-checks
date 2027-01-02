"""hess_inv of L-BFGS-B: wrong order of the stored pairs, and identity as the start matrix."""

import numpy as np
import scipy
from scipy.optimize import LbfgsInvHessProduct, minimize, rosen, rosen_der

print("SciPy", scipy.__version__)

# 1. Start matrix. A least-squares fit of a cubic polynomial to 100 points with error 0.01.
x = np.linspace(-1, 1, 100)
a = np.vander(x, 4) / 0.01
y = a @ [1, 2, 3, 4] + np.random.default_rng(1).normal(size=100)
f, g = lambda p: 0.5 * np.sum((a @ p - y) ** 2), lambda p: a.T @ (a @ p - y)
truth = np.sqrt(np.diag(np.linalg.inv(a.T @ a)))
for method, options in (("BFGS", {}), ("L-BFGS-B", {}), ("L-BFGS-B", {"ftol": 0, "gtol": 1e-8})):
    r = minimize(f, np.ones(4), jac=g, method=method, options=options)
    h = r.hess_inv if method == "BFGS" else r.hess_inv.todense()
    print(f"{method} {options}: nit {r.nit}, largest distance {np.max(np.abs(r.x - np.linalg.solve(a.T @ a, a.T @ y)) / truth):.1g} sigma, errors / true errors {np.sqrt(np.diag(h)) / truth}")
    print("    pairs stored:", len(getattr(r.hess_inv, "sk", [])))
    if method == "L-BFGS-B" and len(r.hess_inv.sk):
        # the same pairs in the order of the iterations, and the start matrix the solver itself uses
        s, t, last = r.hess_inv.sk, r.hess_inv.yk, r.nit - 2
        if last >= len(s):
            s, t = np.roll(s, -(last + 1) % 10, axis=0), np.roll(t, -(last + 1) % 10, axis=0)
        gamma = (s[-1] @ t[-1]) / (t[-1] @ t[-1])
        h = gamma * LbfgsInvHessProduct(s / gamma**0.5, t * gamma**0.5).todense()
        print("    with both corrected:", np.sqrt(np.diag(h)) / truth)

# 2. Order. The newest pair must fulfil hess_inv @ y = s exactly. It is checked for all stored pairs.
for maxiter in (8, 10, 13, 17, 25):
    r = minimize(rosen, np.tile([-1.2, 1], 5), jac=rosen_der, method="L-BFGS-B", options={"maxiter": maxiter})
    h, s, y = r.hess_inv.todense(), r.hess_inv.sk, r.hess_inv.yk
    last = r.nit - 2  # the last iteration stops before the update
    exact = [i for i in range(len(s)) if np.allclose(h @ y[i], s[i], rtol=1e-6, atol=1e-12)]
    print(f"{r.nit} iterations, {len(s)} pairs: secant equation holds for row {exact}, newest row is {last % 10}")
