# differential_evolution with integrality: neighbouring cases
import warnings, numpy as np, scipy
from collections import Counter
from scipy.optimize import differential_evolution as de, Bounds, LinearConstraint, rosen
print("scipy", scipy.__version__)
# 1 no integers: identical
for kw in ({}, {"updating": "deferred"}, {"strategy": "rand1exp"}, {"x0": [2., 2., 2.]}):
    r = de(rosen, [(0, 2)] * 3, rng=1, **kw); print("continuous", list(kw), r.nit, r.nfev, repr(r.fun), r.x.sum().hex())
# 2 integers between ordinary integer bounds
for name, f, b, ig in (("sphere 1..20", lambda x: np.sum((x - 7) ** 2), [(1, 20)] * 3, True),
                       ("mixed", lambda x: (x[0] - 3) ** 2 + (x[1] - 0.3) ** 2, [(0, 5), (-1, 1)], [True, False]),
                       ("negative", lambda x: np.sum((x + 2) ** 2), [(-5.5, -0.5)] * 2, True)):
    bad = 0; out = []; seen = []
    def g(x): seen.append(x.copy()); return f(x)
    for s in range(20):
        r = de(g, b, integrality=ig, rng=s); out.append((r.fun, r.nfev))
    lo, hi = np.array(b).T; S = np.array(seen); bad = int(((S < lo) | (S > hi)).any(axis=1).sum())
    print(name, "max fun", max(o[0] for o in out), "mean nfev", np.mean([o[1] for o in out]), "calls outside", bad, "of", len(S))
# 3 uniform probability of the integers in the first population
c = Counter()
def h(x): c[float(x[0])] += 1; return 0.0
for s in range(200):
    de(h, [(1, 4.9)], integrality=True, init="random", popsize=20, maxiter=0, polish=False, rng=s)
print("first population over 1..4:", sorted(c.items()))
# 4 x0
for b, x0 in (((1, 2.9), 2.9), ((1, 3), 0.6), ((1, 3), 3.4), ((1, 3), 3.0), ((0.1, 0.7 * 3), 2.0), ((1, 1.9), 1.9)):
    try:
        r = de(lambda x: (x[0] - 2) ** 2, [b], integrality=True, x0=[x0], rng=0); print("x0", x0, "bounds", b, "->", r.x, r.fun)
    except Exception as e: print("x0", x0, "bounds", b, type(e).__name__, e)
# x0 exactly at a bound, continuous
n = 0
rg = np.random.default_rng(0)
for _ in range(2000):
    lo = rg.normal(); hi = lo + rg.exponential()
    for x in (lo, hi):
        try: de(lambda x: 0.0, [(lo, hi)], x0=[x], maxiter=0, polish=False, rng=0, popsize=1)
        except ValueError: n += 1
print("continuous, x0 exactly at a bound refused:", n, "of 4000")
# 5 vectorized, constraint, Bounds object, workers
f = lambda x: -(x[0] + x[1])
r = de(f, Bounds([0, 0], [2.9, 2.9]), integrality=True, vectorized=True, updating="deferred", rng=0); print("vectorized", r.x, r.fun)
r = de(f, Bounds([0, 0], [2.9, 2.9]), integrality=[True, False], constraints=LinearConstraint([1, 1], -np.inf, 4.2), rng=0); print("constraint", r.x, r.fun, r.success)
r = de(f, [(0, 2.9), (1, 1.5)], integrality=True, rng=0); print("single integer", r.x, r.fun, r.nfev)
r = de(lambda x: -x[0], [(1, 1.5)], integrality=True, rng=0); print("only one integer, dim 1", r.x, r.nfev, r.message)
