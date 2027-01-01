"""gh-26416: least_squares(trf, exact) needs 26 calls for a linear problem that one Gauss-Newton step solves."""
import numpy as np, scipy
from scipy.optimize import least_squares
from scipy.optimize._lsq.common import solve_lsq_trust_region
print(scipy.__version__)
J = np.diag([1.0, 0.0]); t = np.array([1e-3, 0.0])
r = least_squares(lambda x: J @ (x - t), np.zeros(2), jac=lambda x: J, method='trf', tr_solver='exact', x_scale=1.0)
print('rank deficient: nfev', r.nfev, 'x', r.x, 'cost', r.cost)
p, alpha, n = solve_lsq_trust_region(2, 2, np.array([-1e-3, 0.]), np.array([1., 0.]), np.eye(2), 1.0)
print('step', p, '(right: [0.001, 0])', 'alpha', alpha)
p, alpha, n = solve_lsq_trust_region(2, 2, np.array([100., 1.]), np.array([100., 1.]), np.eye(2), np.sqrt(2)*(1-1e-8))
print('alpha', alpha, '(right: +2.0e-8)')
