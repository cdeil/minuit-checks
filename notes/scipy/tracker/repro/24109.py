"""gh-24109: trust-constr with keep_feasible=True: constant value and gradient, as in the issue, and a real objective with the same gradient."""
import numpy as np, scipy
from scipy.optimize import minimize, LinearConstraint, Bounds
print(scipy.__version__)
x0 = np.array([0.0, 0.2, 0.4, 0.6, 0.8, 7.0])
g0 = np.array([-3.489e+02, 2.482e+03, -6.102e+03, 6.144e+03, -2.175e+03, -3.327e+00])
A = np.array([[2.5916e-01, -6.9109e-01, 6.3350e-01, -2.3036e-01, 2.8796e-02, 0.0], [-5.5385e-02, 4.4308e-01, -7.7539e-01, 4.4308e-01, -5.5385e-02, 0.0], [2.8796e-02, -2.3036e-01, 6.3350e-01, -6.9109e-01, 2.5916e-01, 0.0]])
funs = {'constant (issue)': lambda x: (2.517115130334325, g0), 'linear': lambda x: (g0 @ (x - x0), g0),
        'quadratic': lambda x: (g0 @ (x - x0) + .5*np.sum((x - x0)**2), g0 + (x - x0))}
for name, f in funs.items():
    for kf in (True, False):
        b = Bounds([-1e-8, 0, 0, 0, 0, 3.0], [0.0] + [np.inf]*5, keep_feasible=kf)
        c = LinearConstraint(A, lb=-1e-10, ub=np.inf, keep_feasible=kf)
        r = minimize(f, x0, method='trust-constr', jac=True, constraints=[c], bounds=b, options=dict(maxiter=200, gtol=1e-6, xtol=1e-8))
        print(name, 'keep_feasible', kf, 'nfev', r.nfev, 'nit', r.nit, r.success, 'optimality %.2g' % r.optimality, 'moved %.2g' % np.abs(r.x - x0).max(), 'constr min %.1e' % (A @ r.x).min())
