# gh-12829: least_squares as the local method of the global optimizers;
# a user-written wrapper does it in basinhopping and dual_annealing, shgo rejects callables
import numpy as np, scipy
from scipy.optimize import basinhopping, dual_annealing, shgo, least_squares, OptimizeResult
print("scipy", scipy.__version__)
t = np.linspace(0, 3, 30)
y = 2 * np.exp(-1.3 * t) * np.cos(4 * t)
res = lambda p: p[0] * np.exp(-p[1] * t) * np.cos(p[2] * t) - y
cost = lambda p: float(np.sum(res(p) ** 2))
b = [(0, 5), (0, 5), (0, 8)]
def lsq(fun, x0, args=(), **kw):
    x0 = np.clip(x0, 1e-9, [5 - 1e-9, 5 - 1e-9, 8 - 1e-9])
    r = least_squares(res, x0, bounds=tuple(zip(*b)))
    return OptimizeResult(x=r.x, fun=2 * r.cost, nfev=r.nfev, success=r.success, message=r.message)
for name, run in (("basinhopping", lambda: basinhopping(cost, [1, 1, 1], minimizer_kwargs={"method": lsq}, niter=20)),
                  ("dual_annealing", lambda: dual_annealing(cost, b, minimizer_kwargs={"method": lsq}, maxiter=100)),
                  ("shgo", lambda: shgo(cost, b, minimizer_kwargs={"method": lsq}, sampling_method="sobol"))):
    try:
        r = run()
        print(f"{name:15s} custom method with least_squares works: fun {r.fun:.3g} x {np.round(r.x, 6)}")
    except Exception as e:
        print(f"{name:15s} {type(e).__name__}: {e}")
