"""hybr started at a point where the derivative is (almost) zero reports success far from a root."""
import scipy
from scipy.optimize import root
print("scipy", scipy.__version__)
for name, f, x0 in [("(x-1)**2-1", lambda x: (x-1)**2 - 1, 1),
                    ("(x-1.6667898)**2-2", lambda x: (x-1.6667898)**2 - 2, 1.66678977)]:
    for m in ("hybr", "lm"):
        r = root(f, x0, method=m)
        print(name, m, "success", r.success, "x", r.x, "f(x)", r.fun, "nfev", r.nfev)
