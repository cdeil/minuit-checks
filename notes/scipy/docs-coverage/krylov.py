"""trust-krylov with a quasi-Newton Hessian: how often does it fail, and when?"""
import warnings; warnings.simplefilter('ignore')
import sys, numpy as np, scipy
from scipy.optimize import *
from scipy.optimize import rosen, rosen_der
import scipy.optimize._trustregion as T
print('SciPy', scipy.__version__)
class Log(OptimizeResult): pass
def probs(i):
    r = np.random.default_rng(i); n = 2+i % 4; A = r.standard_normal((n, n)); A = A@A.T+np.eye(n); b = r.standard_normal(n); x0 = r.uniform(-2, 2, n)
    return dict(rosen=(rosen, rosen_der, x0), quadratic=(lambda x: .5*x@A@x-b@x, lambda x: A@x-b, x0), quartic=(lambda x: float(np.sum(x**4)+x@A@x-b@x), lambda x: 4*x**3+2*A@x-b, x0))
for name in ('rosen', 'quadratic', 'quartic'):
    for m in ('trust-ncg', 'trust-krylov'):
        for H in (BFGS, SR1):
            c = {}; rej = 0; nfev = 0
            for i in range(200):
                f, g, x0 = probs(i)[name]; xs = []
                r = minimize(f, x0, jac=g, hess=H(), method=m, options=dict(maxiter=5000, return_all=True))
                c[r.status] = c.get(r.status, 0)+1; nfev += r.nfev
                if r.status == 2: rej += len(r.allvecs) > 1 and np.array_equal(r.allvecs[-1], r.allvecs[-2])
            print(f'  {name:10s} {m:13s} {H.__name__:5s} status {c}; failures right after a rejected step: {rej}; nfev {nfev}')
