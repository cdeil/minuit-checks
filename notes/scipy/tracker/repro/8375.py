"""gh-8375: does maxiter hold, and does the last callback get the result?"""
import warnings, numpy as np, scipy
from scipy.optimize import minimize, rosen, rosen_der, rosen_hess
warnings.simplefilter('ignore'); print(scipy.__version__)
for m in ('Nelder-Mead', 'Powell', 'CG', 'BFGS', 'Newton-CG', 'L-BFGS-B', 'TNC', 'COBYLA', 'COBYQA', 'SLSQP', 'trust-constr', 'dogleg', 'trust-ncg', 'trust-exact', 'trust-krylov'):
    kw = {}
    if m in ('CG', 'BFGS', 'Newton-CG', 'L-BFGS-B', 'TNC', 'SLSQP', 'trust-constr', 'dogleg', 'trust-ncg', 'trust-exact', 'trust-krylov'): kw['jac'] = rosen_der
    if m in ('dogleg', 'trust-ncg', 'trust-exact', 'trust-krylov'): kw['hess'] = rosen_hess
    out = []
    for n in (1, 5):
        xs = []
        def cb(xk, *a): xs.append(np.array(getattr(xk, 'x', xk), copy=True))
        x0 = [1.3, 1.7] if m == 'dogleg' else [-1.2, 1.]
        r = minimize(rosen, x0, method=m, callback=cb, options={'maxfun' if m == 'TNC' else 'maxiter': n}, **kw)
        out.append(f"maxiter {n}: nit {getattr(r, 'nit', '-')} nfev {r.nfev} callbacks {len(xs)} last==result {bool(xs) and np.array_equal(xs[-1], r.x)}")
    print(f'{m:13s}', ' | '.join(out), '|', r.message)
