"""fsolve with exact Jacobian on a linear 2x2 problem: 'not making good progress' at a converged point.
Same formulas as in the report; then the same with random start states."""
import warnings
import numpy as np, scipy
from scipy.optimize import fsolve
print("scipy", scipy.__version__)
warnings.simplefilter("ignore")
dt, m, k, c = 1e-2, 1.0, 100.0, 10.0
def fun(param, prior):
    (x, v) = param
    (x0, v0) = prior
    eqn1 = m*(v-v0)/dt + c*(v+v0)/2 + k*(x+x0)/2
    eqn2 = (x-x0)/dt - (v+v0)/2
    return (eqn1, eqn2)
J = np.array(((k/2, 1/dt + c/2), (1/dt, -1/2)))
def jac(param, prior):
    return J
def run(p, xtol, fprime):
    x, info, ier, msg = fsolve(fun, p, (p,), fprime, full_output=True, xtol=xtol)
    err = np.abs(np.linalg.solve(J, np.array(fun(x, p)))/x).max()
    return ier, info["nfev"], err
p = (0.009501187648456057427415188954, 0.900237529691211402216310943913)
for name, fp in [("exact Jacobian", jac), ("no Jacobian", None)]:
    print("report,", name, "(ier, nfev, relative error of x):", run(p, 1.5e-8, fp))
rng = np.random.default_rng(1)
P = rng.uniform(-1, 1, (2000, 2))
for xtol in (1e-3, 1.5e-8, 1e-12):
    for name, fp in [("exact Jacobian", jac), ("no Jacobian", None)]:
        R = [run(tuple(q), xtol, fp) for q in P]
        bad = [r for r in R if r[0] != 1]
        print(f"2000 random states, xtol {xtol:g}, {name}: {len(bad)} failures,",
              "largest relative error among them", max([r[2] for r in bad], default=None))
