# dual_annealing with a function that returns value and gradient together
import numpy as np, scipy
from scipy.optimize import dual_annealing, rosen, rosen_der
from scipy.optimize._optimize import MemoizeJac
print("scipy", scipy.__version__); n = [0]
def fg(x): n[0] += 1; return rosen(x), rosen_der(x)
b = [(-2, 2)] * 3
for name, f, kw in (("jac=True", fg, {"jac": True}), ("fun in minimizer_kwargs", rosen, {"fun": fg, "jac": True, "method": "L-BFGS-B"}), ("fun, no method", rosen, {"fun": fg, "jac": True}), ("MemoizeJac", None, None)):
    n[0] = 0
    if f is None: f = MemoizeJac(fg); kw = {"jac": f.derivative, "method": "L-BFGS-B"}
    try: r = dual_annealing(f, b, rng=0, minimizer_kwargs=kw, maxiter=200); print(f"{name:25s}", r.success, r.fun, "nfev", r.nfev, "calls of fg", n[0])
    except Exception as e: print(f"{name:25s}", type(e).__name__, str(e)[:110])
