"""gh-6264: objective returns nan."""
import warnings, numpy as np, scipy
from scipy.optimize import minimize, curve_fit, leastsq, least_squares
warnings.simplefilter('ignore'); print(scipy.__version__)
for m in ('Nelder-Mead', 'Powell', 'CG', 'BFGS', 'L-BFGS-B', 'TNC', 'COBYLA', 'COBYQA', 'SLSQP', 'trust-constr'):
    try:
        r = minimize(lambda x: np.nan, [1.3, .7], method=m); print(m, 'success', r.success, r.message)
    except Exception as e: print(m, type(e).__name__, str(e)[:60])
x = np.linspace(0, 4, 50)
for m in ('lm', 'trf', 'dogbox'):
    try: print('curve_fit', m, curve_fit(lambda x, a, b: np.full_like(x, np.nan), x, x, method=m))
    except Exception as e: print('curve_fit', m, type(e).__name__, str(e)[:60])
r = leastsq(lambda p: np.full(5, np.nan), [1., 2.], full_output=True); print('leastsq', r[0], 'ier', r[4])
