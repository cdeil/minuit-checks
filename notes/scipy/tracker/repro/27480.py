"""gh-27480: a gradient that is one value too short gives a wrong result with success=True."""
import numpy as np, scipy
from scipy.optimize import minimize
print(scipy.__version__)
for m in ('BFGS', 'CG', 'L-BFGS-B', 'SLSQP', 'TNC', 'Newton-CG', 'trust-constr'):
    try:
        r = minimize(lambda x: (x**2).sum(), np.ones(100), jac=lambda x: 2*x[:-1], method=m); print(m, r.success, r.fun)
    except Exception as e: print(m, type(e).__name__, str(e)[:70])
