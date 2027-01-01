"""gh-23660 (pull request 25487): success after the callback raises StopIteration."""
import numpy as np, scipy
from scipy.optimize import minimize, rosen
print(scipy.__version__)
def cb(intermediate_result): raise StopIteration
for m in ('Nelder-Mead', 'Powell', 'CG', 'BFGS', 'L-BFGS-B', 'TNC', 'COBYLA', 'COBYQA', 'SLSQP', 'trust-constr'):
    try: r = minimize(rosen, [-1.2, 1.], method=m, callback=cb); print(m, r.success, r.status, r.message)
    except BaseException as e: print(m, type(e).__name__)
