# gh-25839, gh-25840: shgo documents maxfev as passed to the local method, and f_tol as a criterion of its own
import scipy, scipy.optimize._shgo as S
from scipy.optimize import shgo, rosen
print("scipy", scipy.__version__)
real, got = S.minimize, []
S.minimize = lambda f, x, **k: (got.append(dict(k["options"])), real(f, x, **k))[1]
for m in ("SLSQP", "L-BFGS-B", "Nelder-Mead"):
    got.clear()
    shgo(rosen, [(-2, 2)] * 2, minimizer_kwargs={"method": m, "options": {}}, options={"maxfev": 5})
    print(m, "options that reach the local method with maxfev=5:", got[0])
for o in ({"maxiter": 5}, {"maxiter": 5, "f_tol": 1e9}, {"maxiter": 5, "f_min": 0.0, "f_tol": 1e9}):
    print(o, "iterations", shgo(rosen, [(-2, 2)] * 2, options=dict(o)).nit)
print("maxhgrd in the docstring:", "maxhgrd" in shgo.__doc__)
