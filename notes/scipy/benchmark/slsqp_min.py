"""SLSQP with limits reports success at the start point if the gradient is large."""

import numpy as np
import scipy
from scipy.optimize import minimize

print("SciPy", scipy.__version__)
print("f = scale * (x - 1)**2 with limits -5 and 5, 200 starts")
for scale in (1, 1e4, 1e5, 1e6, 1e7, 1e8):
    out = {"solved": 0, "success at the start": 0, "failure reported": 0}
    for x0 in np.random.default_rng(1).uniform(-4, 4, 200):
        r = minimize(lambda x: scale * (x[0] - 1) ** 2, [x0], jac=lambda x: 2 * scale * (x - 1), method="SLSQP", bounds=[(-5, 5)])
        out["failure reported" if not r.success else "solved" if abs(r.x[0] - 1) < 1e-3 else "success at the start"] += 1
    print(f"scale {scale:.0e}: {out}")
