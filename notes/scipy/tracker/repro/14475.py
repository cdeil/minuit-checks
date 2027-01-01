"""Stop rule of the nonlinear solvers: f_tol and f_rtol are combined with AND."""
import numpy as np, scipy
from scipy.optimize import broyden1, _nonlin
print("scipy", scipy.__version__)
def check(f0, f, **kw):
    t = _nonlin.TerminationCondition(**kw)
    one = np.ones(1)
    t.check(f0*one, one, np.inf*one)
    return bool(t.check(f*one, one, 1e-3*one))
print("|F0|=1e6, |F|=1:  f_rtol=1e-3, f_tol=1e-8 ->", check(1e6, 1., f_rtol=1e-3, f_tol=1e-8))
print("|F0|=1e6, |F|=1:  f_rtol=1e-3, f_tol not set ->", check(1e6, 1., f_rtol=1e-3))
print("|F0|=1e6, |F|=1:  f_rtol=1e-3, f_tol=inf ->", check(1e6, 1., f_rtol=1e-3, f_tol=np.inf))
print("doc:", [l.strip() for l in broyden1.__doc__.splitlines() if "tol" in l or "omitted" in l])
