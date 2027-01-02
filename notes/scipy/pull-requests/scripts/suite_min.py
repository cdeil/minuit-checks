"""Ordinary minimizations: prints one line per run (method, problem, start, nit, nfev, njev, success, |x-x*|, fun) to compare two SciPy versions."""
import sys, warnings, zlib
import numpy as np
from scipy.optimize import minimize, rosen, rosen_der, rosen_hess
warnings.simplefilter("ignore")
N = int(sys.argv[2]) if len(sys.argv) > 2 else 20
def poisson(n=40):
    t = np.linspace(0, 1, n); r = np.random.default_rng(1); k = r.poisson(20*np.exp(-2*t)+5)
    def f(p): m = np.exp(p[0]-np.exp(p[1])*t)+np.exp(p[2]); return np.sum(m-k*np.log(m))
    def g(p):
        a = np.exp(p[0]-np.exp(p[1])*t); m = a+np.exp(p[2]); w = 1-k/m
        return np.array([np.sum(w*a), np.sum(-w*a*t*np.exp(p[1])), np.sum(w)*np.exp(p[2])])
    return f, g, None, lambda r: np.array([3, .7, 1.6])+r.normal(0, .5, 3), None
A = np.diag(10.**np.arange(5)); 
P = {"rosen5": (rosen, rosen_der, rosen_hess, lambda r: r.uniform(-2, 2, 5), np.ones(5)),
 "rosen2": (rosen, rosen_der, rosen_hess, lambda r: r.uniform(-2, 2, 2), np.ones(2)),
 "quad1e4": (lambda x: .5*x@A@x, lambda x: A@x, lambda x: A, lambda r: r.normal(size=5), np.zeros(5)),
 "logcosh": (lambda x: np.sum(np.logaddexp(x-1, 1-x)), lambda x: np.tanh(x-1), lambda x: np.diag(1-np.tanh(x-1)**2), lambda r: r.normal(0, 3, 4), np.ones(4)),
 "quartic1": (lambda x: (x[0]-2)**4+(x[0]-2)**2, lambda x: 4*(x-2)**3+2*(x-2), lambda x: np.array([[12*(x[0]-2)**2+2]]), lambda r: r.normal(0, 4, 1), np.array([2.])),
 "poisson": poisson()}
for m in sys.argv[1].split(","):
    for name, (f, g, h, s, best) in P.items():
        if m in ("Newton-CG", "trust-constr", "trust-exact") and h is None: continue
        r = np.random.default_rng(zlib.crc32(name.encode())); 
        for i in range(N):
            x0 = s(r); kw = dict(hess=h) if m in ("Newton-CG", "trust-constr", "trust-exact") else {}
            if m not in ("Nelder-Mead", "Powell", "COBYLA"): kw["jac"] = g
            try: R = minimize(f, x0, method=m, **kw)
            except Exception as e: print(m, name, i, type(e).__name__, e); continue
            d = np.nan if best is None else np.max(abs(R.x-best))
            print(m, name, i, R.nit, R.nfev, R.get("njev"), R.success, "%.1e" % d, "%.12g" % R.fun)
