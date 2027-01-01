import numpy as np, scipy, warnings
from scipy.optimize import line_search, minimize
warnings.simplefilter("ignore")
print("scipy", scipy.__version__)
f = lambda x: float(np.sum(np.asarray(x) ** 2)); g = lambda x: 2 * np.asarray(x)
for name, xk, pk in (("scalar", 1.0, -1.0), ("0-d array", np.array(1.0), np.array(-1.0)), ("1-d array", np.array([1.0]), np.array([-1.0]))):
    try: print("line_search", name, "alpha =", line_search(f, g, xk, pk)[0])
    except Exception as e: print("line_search", name, type(e).__name__, str(e)[:90])
# gh-26386: valid large c1
def obj(x): return (x[0]) ** 2 + (x[1]) ** 2
def grad(x): return np.array([2 * x[0], 2 * x[1]])
for c1 in (1e-4, 0.4):
    try: print("c1", c1, "alpha =", line_search(obj, grad, np.array([1.8, 1.7]), np.array([-1.0, -1.0]), c1=c1, c2=0.9)[0])
    except Exception as e: print("c1", c1, type(e).__name__, str(e)[:90])
# COBYLA with an objective that is always NaN
r = minimize(lambda x: np.nan, [1.0, 2.0], method="COBYLA"); print("COBYLA nan objective: success", r.success, r.message[:60])
