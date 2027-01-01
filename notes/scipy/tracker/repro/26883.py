# gh-26883: shgo drops part of the second batch of Sobol or Halton points
import numpy as np, scipy
from scipy.optimize import shgo
from scipy.stats import qmc
print("scipy", scipy.__version__)
def f(x):
    return float(min(np.dot(x, x), 256 * np.sum((x - 0.875) ** 2) - 1))
p = qmc.Sobol(d=2, scramble=False).random_base2(4)
for n, it in ((4, 2), (8, 1)):
    seen = set()
    def rec(func, pts):
        pts = list(pts); seen.update(map(tuple, pts)); return list(map(func, pts))
    r = shgo(f, [(0, 1)] * 2, n=n, iters=it, sampling_method="sobol", options={"minimize_every_iter": False}, workers=rec)
    print(f"n {n} iters {it}: Sobol indices evaluated {[i for i, x in enumerate(p) if tuple(x) in seen]} success {r.success} fun {r.fun:.6g} (minimum -1 at index 5)")
