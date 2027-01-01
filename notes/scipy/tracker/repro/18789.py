# gh-18789: integer variables from milp are not exact integers
import numpy as np, scipy
from scipy.optimize import milp, LinearConstraint, linprog
print("scipy", scipy.__version__)
worst, n = 0.0, 0
for s in range(60):
    g = np.random.default_rng(s)
    A = g.random((15, 40)) * g.choice([1, 100], size=(15, 1)); 
    r = milp(-g.random(40), integrality=np.ones(40), bounds=(0, 3), constraints=LinearConstraint(A, ub=A.sum(1) * 0.7), options={"time_limit": 2})
    if r.x is not None:
        d = np.abs(r.x - np.round(r.x)).max(); worst = max(worst, d); n += d > 0
print("60 random problems: not exactly integer in", n, ", largest distance", worst)
for name, f in (("milp", milp), ("linprog", linprog)):
    print(name, "docstring mentions rounding:", "round" in f.__doc__)
