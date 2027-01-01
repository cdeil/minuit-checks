"""gh-26130: trust-constr stops at an error of 1e-8 although gtol asks for more."""
import math, scipy
from scipy.optimize import minimize
print(scipy.__version__)
kw = dict(fun=lambda x: math.cos(x[0]), jac=lambda x: [-math.sin(x[0])], hess=lambda x: [[-math.cos(x[0])]], x0=[2.931166344])
for m, o in (('trust-constr', dict(gtol=1e-20, xtol=1e-20, barrier_tol=1e-20, maxiter=5000)), ('trust-exact', dict(gtol=1e-14)), ('Newton-CG', dict(xtol=1e-14))):
    r = minimize(method=m, options=o, **kw)
    print(m, 'error', r.x[0] - math.pi, 'nfev', r.nfev, 'nit', r.nit)
