"""PR 27522 read check on stock SciPy: how often Nelder-Mead ends at the start bound, and the case its issue warns about."""
import numpy as np, scipy
from scipy.optimize import minimize
print(scipy.__version__)
f = lambda x: 0.01*(x[0] + 1)**2 + (x[1] + 0.75)**2
for s in (None, [[-1., 0.], [-0.95, 0.], [-1., 0.00025]]):
    r = minimize(f, [-1., 0.], method='Nelder-Mead', bounds=[(-1., 1.)]*2, options={'initial_simplex': s}); print('simplex', s, r.x, r.fun, r.success)
