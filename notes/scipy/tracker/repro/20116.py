# gh-20116: milp calls a feasible problem infeasible (x = 0 is a solution)
import numpy as np, scipy
from scipy.optimize import milp, LinearConstraint, Bounds
print("scipy", scipy.__version__)
def solve(h, **o):
    return milp(c=np.zeros(2), constraints=LinearConstraint([[100.4534, h], [100.4534, -h]], ub=[h, 0]), bounds=Bounds([0, 0], [1, 1]), integrality=1, options=o)
for h in (10.0 ** 11, 10.0 ** 12, 10.0 ** 13):
    for o in ({}, {"presolve": False}):
        r = solve(h, **o)
        print(f"h {h:g} {o}: success {r.success} x {r.x} {r.message[:70]}")
bad = {True: [], False: []}
for e in np.arange(6, 15.01, 0.125):
    for p in bad:
        if not solve(10.0 ** e, presolve=p).success:
            bad[p].append(float(e))
print("log10(h) from 6 to 15 in steps of 0.125, called infeasible: with presolve", bad[True], "without", bad[False])
