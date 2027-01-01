# gh-17951: marginals for integer problems, and dual values from milp
import numpy as np, scipy
from scipy.optimize import linprog, milp, LinearConstraint, Bounds
print("scipy", scipy.__version__)
c = -np.array([1, 2, 4, 1.]); A = np.array([[-1, 1, 1, 10], [1, -4, 1, 0.]]); b = [20, 30]
Ae, be = [[0, 1, 0, -.5]], [0]
bd = [(0, 40), (None, None), (None, None), (2, 3)]
for i in (None, [0, 0, 0, 1]):
    r = linprog(c, A, b, Ae, be, bd, integrality=i)
    print("linprog integrality", i, "fun", r.fun, "ineqlin.marginals", r.ineqlin.marginals, "eqlin", r.eqlin.marginals, "upper", r.upper.marginals)
r = milp(c, constraints=LinearConstraint(np.vstack([A, Ae]), [-np.inf, -np.inf, 0], [20, 30, 0]), bounds=Bounds(*np.array([(0, 40), (-np.inf, np.inf), (-np.inf, np.inf), (2, 3)]).T))
print("milp result fields:", sorted(r.keys()))
