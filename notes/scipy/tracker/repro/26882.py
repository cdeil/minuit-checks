# gh-26882: in 3 or more dimensions shgo does not evaluate some Sobol points
import numpy as np, scipy
from scipy.optimize import shgo
from scipy.stats import qmc
print("scipy", scipy.__version__)
seen = set()
def f(x):
    seen.add(tuple(x))
    return float(min(np.sum((x - 0.5) ** 2), 256 * np.dot(x, x) - 1))
r = shgo(f, [(0, 1)] * 3, n=8, sampling_method="sobol")
p = qmc.Sobol(d=3, scramble=False).random_base2(3)
print("Sobol points evaluated:", [i for i, x in enumerate(p) if tuple(x) in seen], "of 0..7; success", r.success, "fun", r.fun, "(minimum -1 at the origin = point 0)")
for dim in (2, 3, 4, 5, 6):
    seen.clear()
    f2 = lambda x: (seen.add(tuple(x)), float(np.sum((x - 0.3) ** 2)))[1]
    shgo(f2, [(0, 1)] * dim, n=64, sampling_method="sobol")
    p = qmc.Sobol(d=dim, scramble=False).random_base2(6)
    print("dim", dim, "n=64: points never evaluated", sum(tuple(x) not in seen for x in p))
