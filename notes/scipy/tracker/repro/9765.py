"""User function that returns the same array object at each call."""
import warnings
import numpy as np, scipy
from scipy.optimize import root, leastsq
print("scipy", scipy.__version__)
warnings.simplefilter("ignore")
def make(reuse):
    y = np.full(1, np.nan)
    def f(x):
        v = x*x - np.log(x + 1)
        if not reuse:
            return v
        y[:] = v
        return y
    return f
for m in ("hybr", "lm", "krylov"):
    for reuse in (False, True):
        r = root(make(reuse), 1.0, method=m)
        print(m, "same array" if reuse else "new array ", "success", r.success, "x", r.x, "nfev", r.get("nfev"))
def jac(x):
    return np.array([[2*x[0] - 1/(x[0]+1)]])
for reuse in (False, True):
    r = root(make(reuse), 1.0, jac=jac, method="hybr")
    print("hybr with jac", "same array" if reuse else "new array ", "success", r.success, "x", r.x)
