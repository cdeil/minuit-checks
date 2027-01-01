"""BFGS returns hess_inv without the update of its last step.

With exact line searches on a quadratic function, BFGS has the exact inverse
Hessian after n steps (Nocedal and Wright, theorem 6.4). SciPy stops before the
n-th update.
"""
import numpy as np
import scipy
from scipy.optimize import minimize

print(scipy.__version__)
r = minimize(lambda x: 2 * x[0] ** 2, [1.01 / 4], jac=lambda x: 4 * x, method="BFGS", options={"gtol": 0.1})
print(f"2 x^2, one step: hess_inv = {r.hess_inv[0, 0]}, exact 0.25")

h = np.diag([2.0, 20.0, 200.0])
r = minimize(lambda x: 0.5 * (x - 1) @ h @ (x - 1), np.zeros(3), jac=lambda x: h @ (x - 1), method="BFGS",
             options={"gtol": 1e-3, "return_all": True})
step = r.allvecs[-1] - r.allvecs[-2]
y = h @ step
a = np.eye(3) - np.outer(step, y) / (step @ y)
fixed = a @ r.hess_inv @ a.T + np.outer(step, step) / (step @ y)
for name, m in (("returned", r.hess_inv), ("with the last update", fixed)):
    print(f"3 parameters, {name}: largest error of sigma {np.max(np.abs(np.sqrt(np.diag(m) * np.diag(h)) - 1)):.1e}")
