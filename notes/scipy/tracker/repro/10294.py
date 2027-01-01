"""Function with two outputs for one unknown: error message per method."""
import numpy as np, scipy
from scipy import optimize
print("scipy", scipy.__version__)
def f(x):
    return np.array([1., 2.]) * x
for method in ["hybr", "lm", "broyden1", "broyden2", "anderson", "linearmixing",
               "diagbroyden", "excitingmixing", "krylov", "df-sane"]:
    try:
        r = optimize.root(f, 1., method=method)
        print(method, "no error, success", r.success, "x", r.x)
    except Exception as e:
        print(method, type(e).__name__ + ":", e)
try:
    optimize.fsolve(f, 1.)
except Exception as e:
    print("fsolve", type(e).__name__ + ":", e)
