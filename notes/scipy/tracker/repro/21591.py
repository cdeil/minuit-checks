# gh-21591: linprog(method='highs') ignores x0
import warnings, numpy as np, scipy
from scipy.optimize import linprog
print("scipy", scipy.__version__)
g = np.random.default_rng(0)
A, b, c = g.random((80, 120)), np.full(80, 10.0), -g.random(120)
r = linprog(c, A, b)
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter("always")
    r2 = linprog(c, A, b, x0=r.x)
print("iterations without x0", r.nit, "; started at the solution", r2.nit, "; warnings", [str(x.message)[:90] for x in w])
