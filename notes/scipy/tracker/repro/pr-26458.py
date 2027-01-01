"""gh-26458: after a failed line search of L-BFGS-B, fun does not belong to x."""
import numpy as np, scipy
from scipy.optimize import minimize, rosen, rosen_der
print(scipy.__version__)
fail = bad = 0; ex = None
for seed in range(300):
    rng = np.random.default_rng(seed)
    f = lambda x: float(rosen(x) + 1e-3*np.sin(1e6*x[0]))     # ripple the gradient does not know
    r = minimize(f, rng.uniform(-2, 2, 2), jac=rosen_der, method='L-BFGS-B', options={'ftol': 0, 'gtol': 1e-12})
    if r.status == 2:
        fail += 1
        if r.fun != f(r.x): bad += 1; ex = ex or (r.fun, f(r.x))
print('failed line searches', fail, 'of 300; fun differs from f(x) in', bad, 'example (fun, f(x))', ex)
