# gh-10831: dual_annealing does not pass its bounds to a local method chosen by the user
import numpy as np, scipy
from scipy.optimize import dual_annealing, minimize
print("scipy", scipy.__version__)
seen = {}
def local(fun, x0, args=(), **kw):
    seen["bounds"] = kw.get("bounds", "missing")
    kw = {k: v for k, v in kw.items() if k in ("jac", "bounds")}
    return minimize(fun, x0, args, method="L-BFGS-B", **kw)
outside = [0]
lo, hi = np.array([1.0, 1.0]), np.array([5.0, 5.0])
def f(x):
    if np.any(x < lo) or np.any(x > hi):
        outside[0] += 1
    return float(np.sum(x * x))            # constrained minimum is 2 at (1, 1)
b = list(zip(lo, hi))
def run(label, **kw):
    outside[0] = 0
    key = "minimizer_kwargs"
    try:
        r = dual_annealing(f, b, maxiter=50, **{key: kw} if kw else {})
    except TypeError:
        key = "local_search_options"
        r = dual_annealing(f, b, maxiter=50, **{key: kw} if kw else {})
    print(f"{label:38s} success {r.success} fun {r.fun:.6f} x {r.x} calls outside the bounds {outside[0]} of {r.nfev}")
run("default")
run("method=L-BFGS-B, no bounds given", method="L-BFGS-B")
run("method=L-BFGS-B, bounds given again", method="L-BFGS-B", bounds=b)
run("method=Nelder-Mead, no bounds given", method="Nelder-Mead")
run("custom callable", method=local)
print("bounds received by the callable:", seen.get("bounds"))
