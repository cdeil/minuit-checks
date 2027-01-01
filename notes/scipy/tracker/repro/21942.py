# gh-21942: shgo ignores an equality constraint; 'eq' is also treated as 'ineq'
from math import log
import numpy as np, scipy
from scipy.optimize import shgo
print("scipy", scipy.__version__)
def f(x):
    return -(log(1 + x[0]) / (1 + x[1] * 10000) + log(1 + x[2]) / (1 + x[3] * 10000))
con = {"type": "eq", "fun": lambda x: x[0] + x[2] - 1}
for m in ("simplicial", "sobol"):
    r = shgo(f, [(0, 1)] * 4, constraints=con, sampling_method=m)
    print(m, "success", r.success, "fun", r.fun, "x", r.x, "violation", None if r.x is None else float(con["fun"](r.x)))
# second case from the comments: h <= 0 everywhere, feasible only at (0.3, 0.7)
con = {"type": "eq", "fun": lambda x: -((x[0] - 0.3) ** 2 + (x[1] - 0.7) ** 2)}
for m in ("simplicial", "sobol"):
    r = shgo(lambda x: (x[0] - 0.1) ** 2 + (x[1] - 0.9) ** 2, [(0, 1)] * 2, constraints=con, sampling_method=m)
    print("touching equality", m, "success", r.success, "fun", r.fun, "x", r.x, r.message)
