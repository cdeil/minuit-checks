"""L-BFGS-B with every kind of bounds: is the projected gradient small, and does TNC or a restart find a lower point?"""
import warnings; warnings.simplefilter('ignore')
import numpy as np, scipy, sys
from scipy.optimize import minimize, rosen, rosen_der, rosen_hess
inf = np.inf; tab = {}
for i in range(int(sys.argv[1]) if len(sys.argv) > 1 else 3000):
    r = np.random.default_rng(i); n = int(r.integers(2, 30)); k = ['lower', 'upper', 'both', 'mixed'][i % 4]
    if i % 3:   # convex, badly scaled: one minimum, so every result can be judged
        q = np.linalg.qr(r.standard_normal((n, n)))[0]; A = q*np.logspace(0, r.uniform(0, 5), n)@q.T; c = r.standard_normal(n)*3
        f = lambda x: .5*(x-c)@A@(x-c)+.1*np.sum(x**4); g = lambda x: A@(x-c)+.4*x**3; kind = 'convex'
    else: f, g, kind = (lambda x: float(rosen(x))), rosen_der, 'rosen'
    lo = r.uniform(-2, .5, n); up = lo+r.uniform(.01, 3, n)
    if k == 'upper': lo[:] = -inf
    if k == 'lower': up[:] = inf
    if k == 'mixed': lo[r.random(n) < .4] = -inf; up[r.random(n) < .4] = inf
    x0 = np.clip(r.uniform(-2, 2, n), lo, up)
    s = minimize(f, x0, jac=g, method='L-BFGS-B', bounds=list(zip(lo, up)), options=dict(ftol=1e-14, gtol=1e-7, maxiter=20000, maxfun=50000))
    pg = np.abs(s.x-np.clip(s.x-g(s.x), lo, up)).max()
    t = tab.setdefault((kind, k), dict(runs=0, success=0, not_stationary=0, outside=0, worse=0)); t['runs'] += 1; t['success'] += bool(s.success); t['not_stationary'] += bool(s.success) and pg > 1e-2
    t['outside'] += bool(np.any((s.x < lo) | (s.x > up)))
    if kind == 'convex':
        u = minimize(f, s.x, jac=g, method='SLSQP', bounds=list(zip(lo, up)), options=dict(ftol=1e-15, maxiter=1000)); t['worse'] += u.fun < s.fun-1e-6*(1+abs(s.fun))
print('SciPy', scipy.__version__); [print(k, v) for k, v in sorted(tab.items())]
