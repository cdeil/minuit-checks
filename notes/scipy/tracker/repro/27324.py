# gh-27324: dual_annealing exceeds maxfun, with NaN by about 1000 calls
import numpy as np, scipy
from scipy.optimize import dual_annealing
print("scipy", scipy.__version__)
n = [0]
def count(v):
    def f(x):
        n[0] += 1; return np.nan if v else float(x[0] ** 2)
    return f
for m in (1, 4, 7, 1000):
    n[0] = 0
    dual_annealing(count(0), [(-1, 1)], rng=7, maxiter=20, restart_temp_ratio=0.9, no_local_search=True, maxfun=m)
    print("maxfun", m, "calls", n[0])
n[0] = 0
try:
    dual_annealing(count(1), [(-1, 1)], x0=[0.0], rng=7, maxfun=2, no_local_search=True)
except ValueError as e:
    print("always NaN, maxfun 2: calls", n[0], "ValueError:", str(e)[:60])
