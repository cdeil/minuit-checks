# gh-26959: shgo keeps old triangulation edges, so two iterations give a worse result than one
import numpy as np, scipy
from scipy.optimize import shgo
print("scipy", scipy.__version__)
f = lambda x: float(min(10 * x[0] ** 2, 200 * (x[0] - 0.9) ** 2 - 1))
sample = lambda n, d: np.array([[0.0], [1.0], [0.4], [0.6]])[:n].copy()
for n, it in ((4, 1), (2, 2)):
    r = shgo(f, [(0, 1)], n=n, iters=it, sampling_method=sample, options={"minimize_every_iter": False})
    print(f"n {n} iters {it}: success {r.success} x {r.x[0]:.6g} fun {r.fun:.6g} (minimum -1 at 0.9)")
