"""gh-13695: safety margin in _zoom when a_lo > a_hi. Success and calls of line_search (wolfe2) alone and of BFGS/CG."""
import numpy as np, warnings
from scipy.optimize import _linesearch as ls
warnings.simplefilter("ignore")
def cnt(f):
    def w(a): w.n += 1; return f(a)
    w.n = 0; return w
r = np.random.default_rng(3)
for kind in ("quartic", "cosine", "logcosh", "barrier"):
    for c2 in (.9, .4, .1, .01):
        ok = calls = valid = 0
        q = np.random.default_rng(3)
        for i in range(2000):
            s, t = 10**q.uniform(-2, 2), q.uniform(-1, 1)
            if kind == "quartic": P = lambda a: (s*a-1)**4+t*(s*a-1)**2; D = lambda a: s*(4*(s*a-1)**3+2*t*(s*a-1))
            elif kind == "cosine": P = lambda a: np.cos(s*a+t+1.1)+.01*(s*a)**2; D = lambda a: s*(-np.sin(s*a+t+1.1)+.02*s*a)
            elif kind == "logcosh": P = lambda a: np.logaddexp(s*a-3, 3-s*a); D = lambda a: s*np.tanh(s*a-3)
            else: P = lambda a: np.exp(s*a)-5*s*a*(1+t/2); D = lambda a: s*(np.exp(s*a)-5*(1+t/2))
            p = cnt(P)
            if D(0.) >= 0: continue
            a = ls.scalar_search_wolfe2(p, D, c1=1e-4, c2=c2)
            calls += p.n; valid += 1
            if a[3] is not None and a[0] is not None:
                assert P(a[0]) <= P(0.)+1e-4*a[0]*D(0.)+1e-12 and abs(D(a[0])) <= -c2*D(0.)+1e-12; ok += 1
        print(kind, "c2", c2, "n", valid, "found", ok, "calls", calls)
