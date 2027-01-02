"""L-BFGS-B on strictly convex functions inside a box: how often does it report success away from the minimum?"""
import warnings; warnings.simplefilter('ignore')
import numpy as np, scipy, sys
from scipy.optimize import minimize
def problem(i, cond, nmax=12, quartic=True):
    r = np.random.default_rng(i); n = int(r.integers(2, nmax))
    q = np.linalg.qr(r.standard_normal((n, n)))[0]; A = q*np.logspace(0, cond, n)@q.T; c = r.standard_normal(n)*3; t = .1*quartic
    lo = r.uniform(-2, .5, n); up = lo+r.uniform(.01, 3, n); x0 = np.clip(r.uniform(-2, 2, n), lo, up)
    return (lambda x: .5*(x-c)@A@(x-c)+t*np.sum(x**4)), (lambda x: A@(x-c)+4*t*x**3), A, c, lo, up, x0
def minimum(A, c, lo, up):   # active set enumeration is too slow: projected Newton with many restarts is replaced by lsq_linear
    from scipy.optimize import lsq_linear
    L = np.linalg.cholesky(A).T
    return lsq_linear(L, L@c, (lo, up), method='bvls', tol=1e-14).x
if __name__ == '__main__':
    print('SciPy', scipy.__version__)
    for cond in (0, 1, 2, 3, 4, 5):
        row = []
        for o in ({}, dict(ftol=1e-14, gtol=1e-8)):
            bad = ok = 0; worst = (0, 0); N = 2000
            for i in range(N):
                f, g, A, c, lo, up, x0 = problem(i, cond, quartic=False); xm = minimum(A, c, lo, up); fm = f(xm)
                s = minimize(f, x0, jac=g, method='L-BFGS-B', bounds=list(zip(lo, up)), options=o)
                if s.success:
                    ok += 1; rel = (s.fun-fm)/max(abs(fm), 1); bad += rel > 1e-3; worst = max(worst, (float(rel), i))
            row.append(f'success {ok}, more than 1e-3 above {bad}, worst {worst[0]:.2g} (seed {worst[1]})')
        print(f'condition 1e{cond}: default options: {row[0]}; ftol=1e-14: {row[1]}')
