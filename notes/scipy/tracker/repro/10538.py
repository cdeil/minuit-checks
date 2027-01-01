# gh-10538: shgo with default settings fails when f(a) == f((a+b)/2) == f(b)
import scipy
from scipy.optimize import shgo
print("scipy", scipy.__version__)
f = lambda x: float(x[0] * (x[0] - 1.0) * (x[0] - 0.5))
for kw in ({}, {"n": 101}, {"sampling_method": "sobol"}):
    r = shgo(f, [(0, 1)], **kw)
    print(kw, "success", r.success, "fun", r.fun, "x", r.x, "nfev", r.nfev)
print("expected: fun -0.048113 at x 0.788675")
