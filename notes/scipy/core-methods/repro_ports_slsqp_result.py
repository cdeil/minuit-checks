"""SLSQP: res.jac is sometimes the gradient at the previous point."""
import numpy as np
import scipy
from scipy.optimize import minimize

print("SciPy", scipy.__version__)
rng, stale, ratio = np.random.default_rng(3), 0, []
for _ in range(300):
    n = int(rng.integers(1, 9))
    q, _ = np.linalg.qr(rng.normal(size=(n, n)))
    h, c = q @ np.diag(np.logspace(0, 2, n)) @ q.T, rng.normal(size=n)
    r = minimize(lambda x: 0.5 * (x - c) @ h @ (x - c), np.zeros(n), jac=lambda x: h @ (x - c), method="SLSQP")
    true = h @ (r.x - c)
    if np.abs(r.jac - true).max() > 1e-9:
        stale += 1
        ratio.append(np.abs(r.jac).max() / np.abs(true).max())
print(f"jac is not the gradient at x in {stale} of 300 fits; median |jac| / |gradient at x| = {np.median(ratio) if ratio else 1:.3g}")
