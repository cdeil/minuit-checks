# gh-26276: linprog rejects a solution within the tolerance the user gave to HiGHS
import scipy
from scipy.optimize import linprog
print("scipy", scipy.__version__)
for v in (2e-4, 5e-4):
    r = linprog([1.0], A_ub=[[-1.0]], b_ub=[-v], bounds=[(0, None)], method="highs", options={"presolve": False, "primal_feasibility_tolerance": 1e-3})
    print("violation", v, "allowed 1e-3: status", r.status, "success", r.success, "x", r.x)
