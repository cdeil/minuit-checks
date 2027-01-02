# shgo on constrained problems with known solutions (Hock-Schittkowski numbers)
import warnings, numpy as np, scipy, sys, time
from scipy.optimize import shgo
warnings.simplefilter("ignore"); print("scipy", scipy.__version__)
E = lambda f: {"type": "eq", "fun": f}; I = lambda f: {"type": "ineq", "fun": f}
P = {
 "HS6": (lambda x: (1 - x[0]) ** 2, [(-3, 3)] * 2, [E(lambda x: 10 * (x[1] - x[0] ** 2))], 0.0),
 "HS7": (lambda x: np.log(1 + x[0] ** 2) - x[1], [(-4, 4)] * 2, [E(lambda x: (1 + x[0] ** 2) ** 2 + x[1] ** 2 - 4)], -np.sqrt(3)),
 "HS26": (lambda x: (x[0] - x[1]) ** 2 + (x[1] - x[2]) ** 4, [(-3, 3)] * 3, [E(lambda x: (1 + x[1] ** 2) * x[0] + x[2] ** 4 - 3)], 0.0),
 "HS27": (lambda x: 0.01 * (x[0] - 1) ** 2 + (x[1] - x[0] ** 2) ** 2, [(-3, 3)] * 3, [E(lambda x: x[0] + x[2] ** 2 + 1)], 0.04),
 "HS28": (lambda x: (x[0] + x[1]) ** 2 + (x[1] + x[2]) ** 2, [(-3, 3)] * 3, [E(lambda x: x[0] + 2 * x[1] + 3 * x[2] - 1)], 0.0),
 "HS39": (lambda x: -x[0], [(-3, 3)] * 4, [E(lambda x: x[1] - x[0] ** 3 - x[2] ** 2), E(lambda x: x[0] ** 2 - x[1] - x[3] ** 2)], -1.0),
 "HS40": (lambda x: -np.prod(x), [(-2, 2)] * 4, [E(lambda x: x[0] ** 3 + x[1] ** 2 - 1), E(lambda x: x[0] ** 2 * x[3] - x[2]), E(lambda x: x[3] ** 2 - x[1])], -0.25),
 "HS63": (lambda x: 1000 - x[0]**2 - 2*x[1]**2 - x[2]**2 - x[0]*x[1] - x[0]*x[2], [(0, 10)] * 3, [E(lambda x: 8*x[0] + 14*x[1] + 7*x[2] - 56), E(lambda x: x @ x - 25)], 961.7151721),
 "HS71": (lambda x: x[0] * x[3] * (x[0] + x[1] + x[2]) + x[2], [(1, 5)] * 4, [I(lambda x: np.prod(x) - 25), E(lambda x: x @ x - 40)], 17.0140173),
 "HS60": (lambda x: (x[0] - 1) ** 2 + (x[0] - x[1]) ** 2 + (x[1] - x[2]) ** 4, [(-10, 10)] * 3, [E(lambda x: x[0] * (1 + x[1] ** 2) + x[2] ** 4 - 4 - 3 * np.sqrt(2))], 0.03256820025),
 "circle sin": (lambda x: np.sin(3*x[0]) + np.cos(4*x[1]) + .3*x[0], [(-2, 2)] * 2, [E(lambda x: x @ x - 1)], min((np.sin(3*np.cos(t)) + np.cos(4*np.sin(t)) + .3*np.cos(t)) for t in np.linspace(0, 2*np.pi, 40001))),
 "gh21942": (lambda x: -(np.log(1 + x[0]) / (1 + x[1] * 1e4) + np.log(1 + x[2]) / (1 + x[3] * 1e4)), [(0, 1)] * 4, [E(lambda x: x[0] + x[2] - 1)], -0.8109302162),
 # inequalities only
 "HS35 ineq": (lambda x: 9 - 8*x[0] - 6*x[1] - 4*x[2] + 2*x[0]**2 + 2*x[1]**2 + x[2]**2 + 2*x[0]*x[1] + 2*x[0]*x[2], [(0, 3)] * 3, [I(lambda x: 3 - x[0] - x[1] - 2 * x[2])], 1 / 9),
 "HS43 ineq": (lambda x: x[0]**2 + x[1]**2 + 2*x[2]**2 + x[3]**2 - 5*x[0] - 5*x[1] - 21*x[2] + 7*x[3], [(-4, 4)] * 4, [I(lambda x: 8 - x @ x - x[0] + x[1] - x[2] + x[3]), I(lambda x: 10 - x[0]**2 - 2*x[1]**2 - x[2]**2 - 2*x[3]**2 + x[0] + x[3]), I(lambda x: 5 - 2*x[0]**2 - x[1]**2 - x[2]**2 - 2*x[0] + x[1] + x[3])], -44.0),
 "HS12 ineq": (lambda x: .5*x[0]**2 + x[1]**2 - x[0]*x[1] - 7*x[0] - 7*x[1], [(-5, 5)] * 2, [I(lambda x: 25 - 4*x[0]**2 - x[1]**2)], -30.0),
}
tot = {"good": 0, "feasible but worse": 0, "WRONG: infeasible, success": 0, "no success": 0}; calls = 0
for k, (f, b, con, ref) in P.items():
    line = []
    for m, n, it in (("simplicial", None, 1), ("simplicial", None, 3), ("sobol", 64, 1), ("halton", 100, 1)):
        c = [0]
        def g(x): c[0] += 1; return float(f(x))
        r = shgo(g, b, constraints=con, n=n, iters=it, sampling_method=m); calls += c[0]
        if r.x is None or not r.success: s = "no success"
        else:
            v = max([abs(float(q["fun"](r.x))) if q["type"] == "eq" else max(0, -float(q["fun"](r.x))) for q in con])
            s = "WRONG: infeasible, success" if v > 1e-4 else "good" if r.fun < ref + 1e-4 * max(1, abs(ref)) else "feasible but worse"
        tot[s] += 1; line.append(f"{s[:8]} {'-' if r.fun is None else format(r.fun, '.5g')} ({c[0]})")
    print(f"{k:12s} {ref:9.5g}", " | ".join(line))
print(tot, "calls", calls)
