"""newton without derivative (secant): returns a point that is not a root, without an error."""
import warnings
import numpy as np, scipy
from scipy.optimize import newton, root_scalar
print("scipy", scipy.__version__)
warnings.simplefilter("ignore")
def f(x):
    return x**4 - x**2 + 1        # has no real root
x = newton(f, 0.001)
print("no real root: newton returns", x, "f", f(x))
for m in ("secant", None):
    r = root_scalar(f, x0=0.001, method=m)
    print("root_scalar method", m, "converged", r.converged, "root", r.root, "flag", r.flag)
def g(x, k, xoff):
    return 1/(1 + np.exp(-k*(x-xoff))) - 0.5
for k in [1e-3, 1, 1e3, 1e6, 1e9, 1e12, 1e20]:
    xoff = np.sqrt(2)/k
    try:
        print(f"k {k:g} true {xoff:.6g} newton {newton(g, xoff*1.01, args=(k, xoff), tol=1e-3/k):.6g}",
              f"with x1: {newton(g, xoff*1.01, x1=xoff*1.02, args=(k, xoff), tol=1e-3/k):.6g}")
    except RuntimeError as e:
        print(f"k {k:g} true {xoff:.6g} RuntimeError {e}")
