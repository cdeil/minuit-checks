# gh-18717: shgo with the default 'simplicial' sampling misses feasible points and good minima
import numpy as np, scipy
from scipy.optimize import shgo, rosen
print("scipy", scipy.__version__)
b = [(0, 20)] * 3
two = [{"type": "ineq", "fun": lambda x, i=i: x[i + 1] - x[i] - 0.1} for i in range(2)]
plus = [{"type": "ineq", "fun": lambda x, i=i: x[i + 1] - x[i] + 0.1} for i in range(2)]
for name, c in (("two constraints, -0.1", two), ("two constraints, +0.1", plus), ("first constraint only", two[:1])):
    for m in ("simplicial", "sobol"):
        r = shgo(rosen, b, constraints=c, sampling_method=m)
        slack = None if r.x is None else min(k["fun"](r.x) for k in c)
        print(f"{name:22s} {m:10s} success {r.success} fun {r.fun} x {r.x} smallest slack {slack}")
for m in ("simplicial", "sobol"):
    r = shgo(rosen, [(0, 0.5)] * 5, sampling_method=m)
    print("no constraints, [0, 0.5]^5", m, "success", r.success, "fun", r.fun)
r = shgo(lambda x: (x[0] - 1) ** 2 + (x[1] - 2) ** 2, [(0, 20)] * 2, constraints={"type": "ineq", "fun": lambda x: x[1] - x[0] - 0.1})
print("quadratic, exact (1, 2) with 0:", r.success, r.fun, r.x)
