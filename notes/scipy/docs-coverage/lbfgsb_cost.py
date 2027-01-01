"""Cost of the changed condition: calls for L-BFGS-B with bounds on six families of functions."""
import warnings; warnings.simplefilter('ignore')
import numpy as np, time, os
from scipy.optimize import minimize, rosen, rosen_der
from lbfgsb_stall import problem
def fams(i):
    r = np.random.default_rng(i); n = int(r.integers(2, 40)); lo = r.uniform(-2, .5, n); up = lo+r.uniform(.3, 3, n); x0 = r.uniform(lo, up)
    yield 'rosen', lambda x: float(rosen(x)), rosen_der, lo, up, x0
    f, g, A, c, l, u, y = problem(i, 3); yield 'quartic cond 1e3', f, g, l, u, y
    f, g, A, c, l, u, y = problem(i, 2, nmax=100); yield 'quartic n<100', f, g, l, u, y
    X = r.standard_normal((200, n)); yb = (r.random(200) < .5)*2.-1
    yield 'logistic, x>=0', lambda w: float(np.logaddexp(0, -yb*(X@w)).sum()+.5*w@w), lambda w: w-X.T@(yb/(1+np.exp(yb*(X@w)))), np.zeros(n), np.full(n, np.inf), np.ones(n)
    t = np.linspace(0, 10, 60); mu = lambda p: p[0]*np.exp(-t/p[1])+p[2]+p[3]*np.exp(-.5*((t-p[4])/p[5])**2); d = r.poisson(mu([50, 2, 5, 20, r.uniform(3, 7), .5]))
    from scipy.special import xlogy
    nll = lambda p: float((mu(p)-xlogy(d, mu(p))).sum())
    yield 'Poisson fit, 6 parameters', nll, None, np.array([0, .1, .01, 0, 2, .1]), np.array([500, 20, 50, 100, 8, 2.]), np.array([30, 1, 3, 10, 5, 1.])
    Q = r.standard_normal((n, n)); M = Q.T@Q/n
    yield 'nonconvex', lambda x: float(.5*x@M@x+np.sum(np.cos(3*x))), lambda x: M@x-3*np.sin(3*x), lo, up, x0
tab = {}
for i in range(300):
    for nm, f, g, lo, up, x0 in fams(i):
        s = minimize(f, x0, jac=g, method='L-BFGS-B', bounds=list(zip(lo, up)), options=dict(maxiter=10000, maxfun=100000)); t = tab.setdefault(nm, [0, 0, 0., 0]); t[0] += s.nit; t[1] += s.nfev; t[2] += s.fun; t[3] += s.success
print('eta', os.environ.get('LB_ETA')); [print(f'  {k:28s} nit {v[0]:7d} nfev {v[1]:7d} sum of f {v[2]:.8g} success {v[3]}') for k, v in tab.items()]
