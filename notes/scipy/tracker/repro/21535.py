"""bisect over values: number of calls for roots of extreme size, tightest tolerances."""
import numpy as np, scipy
from scipy.optimize import root_scalar
print("scipy", scipy.__version__)
for name, f, a, b in [("x-1e-20 on [0,1]", lambda x: x-1e-20, 0., 1.), ("x-1e100 on [0,1e200]", lambda x: x-1e100, 0., 1e200)]:
    for m in ("bisect", "brentq", "toms748"):
        r = root_scalar(f, bracket=(a, b), method=m, xtol=5e-324, rtol=4*np.finfo(float).eps, maxiter=5000)
        print(name, m, "calls", r.function_calls, "root", r.root)
