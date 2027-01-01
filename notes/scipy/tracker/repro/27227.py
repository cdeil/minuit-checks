"""gh-27227: Nelder-Mead started at a lower bound reports success without moving."""
import scipy
from scipy.optimize import minimize
print(scipy.__version__)
for s in (-1., 1.):
    r = minimize(lambda x: x[0]**2, [s], method='Nelder-Mead', bounds=[(-1., 1.)])
    print('start', s, 'x', r.x, 'fun', r.fun, 'nfev', r.nfev, r.success)
