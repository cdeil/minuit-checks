# gh-27334: shgo does not count the sampling calls after the last local search
import scipy
from scipy.optimize import shgo
print("scipy", scipy.__version__)
for m in ("simplicial", "sobol"):
    for it in (1, 2, 3, 20):
        c = []
        r = shgo(lambda x: (c.append(1), float(x[0] ** 2))[1], [(0, 1)], iters=it, sampling_method=m)
        print(f"{m} iters {it}: nfev {r.nfev}, real calls {len(c)}")
