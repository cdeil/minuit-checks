"""L-BFGS-B: is result.fun == fun(result.x), for every way to stop."""
import numpy as np, warnings, collections
from scipy.optimize import minimize, rosen, rosen_der
warnings.simplefilter("ignore")
r = np.random.default_rng(0); C = collections.defaultdict(lambda: [0, 0, 0])
def stop(intermediate_result):
    if r.random() < .1: raise StopIteration
for i in range(3000):
    n = int(r.integers(1, 6)); x0 = r.uniform(-3, 3, n); k = i % 6; o = {}; kw = {}
    F = lambda x: rosen(x) if n > 1 else (x[0]-1)**4; G = lambda x: rosen_der(x) if n > 1 else 4*(x-1)**3
    f, g = F, G
    if r.random() < .5: kw["bounds"] = [(-3, .5)]*n; x0 = np.minimum(x0, .5)
    if k == 0: o["maxls"] = int(r.integers(1, 4))
    if k == 1: o["maxfun"] = int(r.integers(1, 30))
    if k == 2: o["maxiter"] = int(r.integers(1, 10))
    if k == 3: kw["callback"] = stop
    if k == 4: g = lambda x: G(x)*(-1 if np.sum(x) > 1 else 1)
    if k == 5: f = lambda x: np.nan if x[0] > .3 else F(x)
    R = minimize(f, x0, jac=g, method="L-BFGS-B", options=o, **kw); c = C[R.message[:60]]; c[0] += 1
    v = f(R.x); c[1] += not (v == R.fun or (v != v and R.fun != R.fun)); c[2] += not np.array_equal(g(R.x), R.jac, equal_nan=True)
for k, v in C.items(): print(k, "| n, fun wrong, jac wrong:", v)
