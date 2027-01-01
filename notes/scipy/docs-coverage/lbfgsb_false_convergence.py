"""L-BFGS-B reports success at a point that is not a minimum. Two parameters, convex, x >= 0."""
import numpy as np
import scipy
from scipy.optimize import minimize

A, c = np.array([[8, -3], [-3, 2]]), np.array([1, -1])
f, g = lambda x: 0.5 * (x - c) @ A @ (x - c), lambda x: A @ (x - c)
print("SciPy", scipy.__version__, "  minimum: x = (1.375, 0), f = 0.4375")
for method in ("L-BFGS-B", "TNC", "SLSQP", "trust-constr", "Nelder-Mead", "Powell", "COBYQA"):
    r = minimize(f, [2, 1], jac=None if method in ("Nelder-Mead", "Powell", "COBYQA") else g, method=method, bounds=[(0, None)] * 2)
    print(f"{method:13s} success {r.success}  x {np.round(r.x, 4)}  f {r.fun:.4f}  gradient {np.round(g(r.x), 3)}")
