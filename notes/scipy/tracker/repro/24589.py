"""brentq on x**3 in (-0.5, 1/3) with the tightest tolerances: number of calls."""
from sys import float_info
import scipy
from scipy.optimize import root_scalar
print("scipy", scipy.__version__)
def f(x):
    return x**3
for method in ["brentq", "brenth", "ridder", "toms748", "bisect"]:
    r = root_scalar(f, bracket=[-0.5, 1/3], method=method,
                    rtol=4*float_info.epsilon, xtol=float_info.min, maxiter=10000)
    print(method, r.converged, "calls", r.function_calls, "root", r.root, "f", f(r.root))
r = root_scalar(f, bracket=[-0.5, 1/3], method="brentq")
print("brentq, default tolerances:", "calls", r.function_calls, "root", r.root)
