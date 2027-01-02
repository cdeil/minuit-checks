# linprog: primal_feasibility_tolerance. Does the second check of the solution accept too much?
import warnings, numpy as np, scipy
from scipy.optimize import linprog
warnings.simplefilter("ignore")
print("scipy", scipy.__version__)
def viol(r, A, b, lb): return max(0.0, (A @ r.x - b).max(), (lb - r.x).max())
# 1 x >= v and x <= 0: infeasible by v
for tol in (None, 1e-3, 1e-2, 0.2, "abc", np.nan, -1, 1e40):
    out = []
    for v in (2e-4, 9e-4, 2e-3, 5e-3, 5e-2, 1.0):
        for m in ("highs-ds", "highs-ipm"):
            try: r = linprog([1.0], A_ub=[[-1.0], [1.0]], b_ub=[-v, 0.0], method=m, options={"presolve": False, "primal_feasibility_tolerance": tol}); out.append(r.status)
            except Exception as e: out.append(type(e).__name__)
    print("tolerance", tol, "status (ds, ipm) for infeasible by 2e-4 9e-4 2e-3 5e-3 5e-2 1:", out)
# 2 badly scaled random problems: accepted with a violation above the tolerance?
rng = np.random.default_rng(1)
for tol in (1e-3, 1e-2):
    n = acc = over = rej = 0; worst = 0
    for _ in range(1500):
        k, m = rng.integers(2, 12, 2); A = rng.normal(size=(m, k)) * 10 ** rng.uniform(-3, 4, (m, 1)) * 10 ** rng.uniform(-3, 3, (1, k)); x = np.abs(rng.normal(size=k)) / np.abs(A).max(0)
        b = A @ x + rng.choice([0, 0, 5e-4, -5e-4, -3e-3], m); c = rng.normal(size=k) + np.abs(A).sum(0) * .01
        meth = ("highs-ds", "highs-ipm")[_ % 2]
        r = linprog(c, A, b, method=meth, options={"primal_feasibility_tolerance": tol, "presolve": bool(_ % 3)})
        n += 1
        if r.status == 0:
            acc += 1; v = viol(r, A, b, 0); worst = max(worst, v); over += v > tol * 1.001
        rej += r.status == 4 and r.x is not None
    print("tol", tol, "problems", n, "accepted", acc, "of these above the tolerance", over, "largest violation", worst, "rejected with status 4 and a solution", rej)
# 3 integers: the integer solver has its own tolerance
c = [1.0]
for o in ({"primal_feasibility_tolerance": 1e-3}, {"mip_feasibility_tolerance": 1e-3}, {"mip_feasibility_tolerance": 1e-3, "primal_feasibility_tolerance": 1e-3}):
    r = linprog([1.0, 1.0], A_ub=[[-1.0, 0], [0, -1]], b_ub=[-5e-4, -1], bounds=[(0, None)] * 2, integrality=[1, 1], options=o | {"presolve": False}); print("integer", o, r.status, r.x)
