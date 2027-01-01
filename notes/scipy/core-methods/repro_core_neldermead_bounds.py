"""Nelder-Mead with bounds reports success away from a minimum that is inside the box.

Points outside are moved onto the bound. If all points of the simplex get the same
value of one parameter, that parameter never changes again. A second fit from the
result, with a new simplex that points inwards, helps.
"""
import numpy as np
import scipy
from scipy.optimize import minimize

print(scipy.__version__)
opts = {"xatol": 1e-6, "fatol": 1e-9, "maxiter": 20000, "maxfev": 20000}
for n in (2, 3, 5, 8):
    wrong = flat = again = free = 0
    for seed in range(300):
        rng = np.random.default_rng(seed)
        q, _ = np.linalg.qr(rng.normal(size=(n, n)))
        h = (q * np.geomspace(1, 30, n)) @ q.T
        m, x0 = rng.uniform(0.2, 0.8, n), rng.uniform(0.1, 0.9, n)
        fcn = lambda x: (x - m) @ h @ (x - m)
        box = [(0, 1)] * n
        free += minimize(fcn, x0, method="Nelder-Mead", options=opts).fun > 1e-4
        r = minimize(fcn, x0, method="Nelder-Mead", bounds=box, options=opts)
        if r.success and r.fun > 1e-4:
            wrong += 1
            flat += np.any(np.ptp(r.final_simplex[0], axis=0) == 0)
        simplex = np.tile(r.x, (n + 1, 1))
        simplex[range(1, n + 1), range(n)] += np.where(r.x > 0.5, -0.1, 0.1)
        r = minimize(fcn, r.x, method="Nelder-Mead", bounds=box, options={**opts, "initial_simplex": simplex})
        again += r.fun > 1e-4
    print(f"n = {n}: wrong without bounds {free}, with bounds {wrong} of 300 ({flat} flat), after a second fit {again}")
