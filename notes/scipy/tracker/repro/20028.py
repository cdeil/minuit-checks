# gh-20028: shgo drops the options meant for the local minimizer
import numpy as np, scipy, warnings
from scipy.optimize import shgo, minimize
import scipy.optimize._shgo as S
print("scipy", scipy.__version__)
got = []
def spy(fun, x0, **kw):
    r = minimize(fun, x0, **kw)
    got.append((dict(kw["options"]), r.nit))
    return r
S.minimize = spy
def f(x):
    return 24.55 * x[0] + 26.75 * x[1] + 39 * x[2] + 40.50 * x[3]
g1 = lambda x: 2.3 * x[0] + 5.6 * x[1] + 11.1 * x[2] + 1.3 * x[3] - 5
g2 = lambda x: (12 * x[0] + 11.9 * x[1] + 41.8 * x[2] + 52.1 * x[3] - 21
                - 1.645 * np.sqrt(0.28 * x[0] ** 2 + 0.19 * x[1] ** 2 + 20.5 * x[2] ** 2 + 0.62 * x[3] ** 2))
h1 = lambda x: x[0] + x[1] + x[2] + x[3] - 1
cons = ({"type": "ineq", "fun": g1}, {"type": "ineq", "fun": g2}, {"type": "eq", "fun": h1})
for asked in ({"maxiter": 2}, {"maxiter": 2, "ftol": 1e-3}):
    got.clear()
    local = dict(asked)
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        shgo(f, [(0, 1.0)] * 4, n=150, constraints=cons, minimizer_kwargs={"options": local})
    print("asked for", asked, "| the caller's dict afterwards", local, "| passed on and iterations:", got, "| warnings:", len(w))
