# gh-16260: shgo returns a point that violates an equality constraint, success=True
import numpy as np, scipy
from scipy.optimize import shgo
print("scipy", scipy.__version__)
cons = {"type": "eq", "fun": lambda x: x[0] + x[1] + x[2] + x[3] - 1}
for m in ("simplicial", "sobol"):
    r = shgo(lambda x: -np.prod(x), bounds=[(0, 1)] * 4, constraints=cons, sampling_method=m)
    print(m, "success", r.success, "fun", r.fun, "x", r.x, "sum(x), must be 1:", None if r.x is None else float(np.sum(r.x)))
