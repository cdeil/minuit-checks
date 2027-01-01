# gh-27310: dual_annealing forgets a better point found at a restart; NaN at the start sticks
import numpy as np, scipy
from scipy.optimize import dual_annealing
print("scipy", scipy.__version__)
bad = 0
for s in range(100):
    v = []
    r = dual_annealing(lambda x: (v.append(float(x[0] ** 2)), v[-1])[1], [(-1, 1)], rng=s, maxiter=2, restart_temp_ratio=0.9, no_local_search=True)
    bad += r.fun > min(v)
print("forced restart, 100 seeds: result worse than the best evaluation in", bad)
bad = 0
for s in range(20):
    v = []
    r = dual_annealing(lambda x: (v.append(float(np.sum(x ** 2 - 10 * np.cos(2 * np.pi * x)) + 20)), v[-1])[1], [(-5, 5)] * 2, rng=s, no_local_search=True)
    bad += r.fun > min(v)
print("default parameters without local search, 20 seeds: worse in", bad)
g = lambda x: np.nan if x[0] == 0 else float(x[0] ** 2)
r = dual_annealing(g, [(-1, 1)], x0=[0.0], rng=7)
print("NaN at x0: success", r.success, "fun", r.fun, "x", r.x, "f(x)", g(r.x))
