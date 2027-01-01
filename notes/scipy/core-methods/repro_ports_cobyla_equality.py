"""COBYLA with the equality x[k] = value: success at points that are not the minimum (since SciPy 1.16)."""
import numpy as np
import scipy
from scipy.optimize import minimize

print("SciPy", scipy.__version__)
# two inequalities instead of one equality, so that it also runs with the Fortran version in SciPy 1.15 and older
fix = [{"type": "ineq", "fun": lambda x: x[0] - 2}, {"type": "ineq", "fun": lambda x: 2 - x[0]}]
for name, cons in {"two inequalities": fix, "equality": {"type": "eq", "fun": lambda x: x[0] - 2}}.items():
    for tol in (1e-4, 1e-8):
        try:
            r = minimize(lambda x: (x[0] - 1) ** 2 + (x[1] - 2) ** 2 + (x[2] + 3) ** 2, [0, 0, 0], constraints=cons, method="COBYLA", tol=tol)
            print(f"{name}, tol {tol}: success {r.success}, x = {np.round(r.x, 4)}, fun = {r.fun:.6g} (exact: x = [2 2 -3], fun = 1)")
        except ValueError as e:
            print(f"{name}: {e}")

wrong = 0
rng = np.random.default_rng(1)
for _ in range(100):
    n = int(rng.integers(2, 5))
    k, c, x0 = int(rng.integers(0, n)), rng.normal(size=n), rng.normal(size=n)
    best = c.copy()
    best[k] += rng.choice([-1, 1])
    cons = [{"type": "ineq", "fun": lambda x: x[k] - best[k]}, {"type": "ineq", "fun": lambda x: best[k] - x[k]}]
    r = minimize(lambda x: np.sum((x - c) ** 2), x0, constraints=cons, method="COBYLA", tol=1e-6)
    wrong += r.success and np.abs(r.x - best).max() > 0.01
print(f"random problems: success with x wrong by more than 0.01 in {wrong} of 100")
