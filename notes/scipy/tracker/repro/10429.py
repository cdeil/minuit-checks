# gh-10429: shgo with default settings does not solve "minimize the variance at a fixed mean"
import numpy as np, scipy
from scipy.optimize import shgo
print("scipy", scipy.__version__)
cons = {"type": "eq", "fun": lambda x: np.mean(x) - 0.5}
for kw in ({}, {"n": 99}, {"sampling_method": "sobol"}):
    r = shgo(np.var, bounds=6 * [(0, 1)], constraints=cons, **kw)
    print(kw, "success", r.success, "fun", r.fun, "x", None if r.x is None else np.round(r.x, 6), "nfev", r.nfev)
