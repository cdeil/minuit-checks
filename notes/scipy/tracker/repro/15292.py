# gh-15292: dual_annealing has no stopping rule except the limits and the callback
import scipy
from scipy.optimize import dual_annealing
print("scipy", scipy.__version__)
def f(x):
    f.n += 1
    return float(x[0] ** 2)
f.n = 0
r = dual_annealing(f, [(-10, 10)])
print("default:", r.message, "nfev", r.nfev, "fun", r.fun)
def cb(x, fun, context):
    return fun < 1e-8
r = dual_annealing(f, [(-10, 10)], callback=cb)
print("callback that returns True:", r.message, "success", r.success, "nfev", r.nfev, "fun", r.fun)
