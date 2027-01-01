"""No issue found: COBYLA reports success when the objective is always nan (since 1.16)."""
import numpy as np, scipy
from scipy.optimize import minimize
print(scipy.__version__)
r = minimize(lambda x: np.nan, [1.3, .7], method='COBYLA'); print(r.success, r.fun, r.x, r.nfev, r.message)
