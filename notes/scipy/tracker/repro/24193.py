"""gh-24193: float32 x0 without a gradient: success far from the minimum."""
import warnings, numpy as np, scipy
from scipy.optimize import minimize
warnings.simplefilter('ignore'); print(scipy.__version__)
t = np.array([10., 20., 30.])
for dt in (np.float32, np.float64):
    for m in ('BFGS', 'CG', 'L-BFGS-B', 'SLSQP', 'TNC'):
        try:
            r = minimize(lambda x: np.mean(np.square(x - t)), np.zeros(3, dtype=dt), method=m)
            print(dt.__name__, m, r.success, r.x, 'nfev', r.nfev)
        except Exception as e:
            print(dt.__name__, m, type(e).__name__, e)
