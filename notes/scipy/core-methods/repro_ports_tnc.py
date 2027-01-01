"""TNC: function calls for Rosenbrock with 5 parameters, and for a start on the lower or the upper bound (mirror images)."""
import numpy as np
import scipy
from scipy.optimize import minimize, rosen, rosen_der

print("SciPy", scipy.__version__)
n = [minimize(rosen, np.full(5, a), jac=rosen_der, method="TNC", options={"maxfun": 1000}).nfev for a in (0, 0.5, 2, -1, 3)]
print("Rosenbrock:", n, "sum", sum(n))
for side in (-1, 1):
    total = 0
    for seed in range(20):
        q, _ = np.linalg.qr(np.random.default_rng(seed).normal(size=(6, 6)))
        h, c = q @ np.diag(np.logspace(0, 2, 6)) @ q.T, np.full(6, 2.0) * side
        total += minimize(lambda x: 0.5 * (x - c) @ h @ (x - c), np.full(6, 1.0 * side), jac=lambda x: h @ (x - c), bounds=[(-1, 1)] * 6, method="TNC").nfev
    print("start on the", "upper" if side > 0 else "lower", "bound:", total, "calls in 20 fits")
