"""gh-10740: SLSQP blames the constraints although there are none (only bounds)."""
import numpy as np, scipy
from scipy.optimize import minimize
print(scipy.__version__)
rng = np.random.default_rng(42); n = 300
r = minimize(lambda x: rng.uniform(), rng.uniform(0, 1, n), bounds=[(0., 1.)]*n, method='SLSQP'); print('random objective:', r.status, r.message)
r = minimize(lambda x: np.nan, np.full(3, .5), bounds=[(0., 1.)]*3, method='SLSQP'); print('nan objective:', r.success, r.status, r.message, r.fun)
