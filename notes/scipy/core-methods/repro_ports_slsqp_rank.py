"""SLSQP without bounds and inequalities: status 7 if the curvatures differ by more than about 1e16 (worked up to SciPy 1.15)."""
import numpy as np
import scipy
from scipy.optimize import minimize

print("SciPy", scipy.__version__)
for h in (1e14, 1e16, 1e18):
    c, d = np.array([h, 1.0]), np.array([1e-9, 3.0])
    r = minimize(lambda x: 0.5 * np.sum(c * (x - d) ** 2), [0, 0], jac=lambda x: c * (x - d), method="SLSQP")
    print(f"curvatures {h:.0e} and 1: success {r.success}, x = {r.x}, {r.message}")
