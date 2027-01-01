"""gh-9966: trust-constr ends at a higher value than the start, with success=True (numbers of size 1e-6)."""
import numpy as np, scipy, warnings
from scipy.optimize import minimize, NonlinearConstraint, Bounds
warnings.simplefilter('ignore'); print(scipy.__version__)
a = np.array([4.82e-07, -6.00e-07, 3.43e-06, -5.94e-07, 2.83e-09]); s = np.array([4.64e-07, 5.41e-07, 9.61e-06, 1.67e-06, 2.07e-09])
f = lambda x: np.sum(((x - a)/s)**2)
def quartic_min(c):  # c[0]*y^4 + ... + c[4], lowest value over y
    r = np.roots([4*c[0], 3*c[1], 2*c[2], c[3]]); y = r[np.abs(r.imag) < 1e-12].real
    return min(np.polyval(c, y))
x0 = np.array([4.50e-06, -6.0e-07, 3.43e-06, -5.94e-07, 2.60e-08])
lo, hi = np.array([2e-16, -4e-05, -4e-05, -4e-05, 2e-16]), np.array([8e-06, 4e-05, 4e-05, 4e-05, 5e-08])
for k in (1., 1e8):
    r = minimize(lambda x: f(x/k), x0*k, jac=lambda x: 2*(x/k - a)/s**2/k, hess=lambda x: np.diag(2/s**2)/k**2, method='trust-constr',
                 constraints=NonlinearConstraint(quartic_min, 0, np.inf), bounds=Bounds(lo*k, hi*k, keep_feasible=True))
    print('scale', k, 'start', f(x0), 'end', r.fun, r.success, r.status, 'nit', r.nit)
