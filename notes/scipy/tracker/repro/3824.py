"""gh-3824: SLSQP stops at the start when the objective is small (absolute ftol)."""
import numpy as np, scipy
from scipy.optimize import minimize
print(scipy.__version__)
for r1 in (0.01, 0.001):
    r = minimize(lambda x: -x[1]*r1, [0., 0.], method='SLSQP', constraints=[{'type': 'eq', 'fun': sum}], bounds=[(-10, 10)]*2)
    print('scale', r1, r.success, r.x, 'nit', r.nit)
