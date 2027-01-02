import numpy as np, scipy, warnings
from scipy.optimize import Bounds, LinearConstraint, milp, linprog
warnings.simplefilter("ignore"); print("scipy", scipy.__version__)
A = np.random.default_rng(5123833489170494244).integers(0, 5, size=(100, 100)); o = np.ones(100)
def m(opt, AA=A, b=25): r = milp(-o, integrality=o, bounds=Bounds(0 * o, o), constraints=LinearConstraint(AA, -np.inf, b), options=opt); print("milp", opt, r.status, r.success, r.message, None if r.x is None else r.fun)
for n in (0, 1, 2): m({"node_limit": n})
m({"time_limit": 0.05}); m({"node_limit": 10, "time_limit": 30})
r = linprog(-o, A, 25 * o, bounds=(0, 1), integrality=o, options={"mip_max_nodes": 1}); print("linprog mip_max_nodes 1:", r.status, r.success, r.message, None if r.x is None else r.fun)
r = linprog(-o, A, 25 * o, bounds=(0, 1), options={"maxiter": 1, "presolve": False}); print("linprog maxiter 1:", r.status, r.success, r.message)
m({"mip_max_improving_sols": 1}); m({"mip_max_leaves": 1})
m({"objective_target": -5.0}); m({"objective_bound": -1e9})
