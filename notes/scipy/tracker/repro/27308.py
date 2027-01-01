# gh-27308: shgo returns a point that is worse than one it has evaluated
import scipy
from scipy.optimize import shgo
print("scipy", scipy.__version__)
ev = []
def f(t):
    x, y, z = t
    v = float(2 * (1 - x) * (1 - z) + z * (1 + x + y)); ev.append((v, t.tolist())); return v
r = shgo(f, [(0, 1)] * 3)
print("success", r.success, "fun", r.fun, "x", r.x, "| best evaluated", min(ev))
