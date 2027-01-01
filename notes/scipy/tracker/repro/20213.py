"""gh-20213: starting exactly on a maximum (zero gradient)."""
import numpy as np, scipy
from scipy.optimize import minimize
print(scipy.__version__)
f = lambda v: np.cos(v[0]) + np.cos(v[1]); g = lambda v: -np.sin(v); h = lambda v: np.diag(-np.cos(v))
for m in ('Newton-CG', 'trust-exact', 'trust-ncg', 'dogleg', 'trust-krylov'):
    try:
        r = minimize(f, [0., 0.], jac=g, hess=h, method=m); print(m, r.success, r.x, r.fun)
    except Exception as e: print(m, type(e).__name__, e)
