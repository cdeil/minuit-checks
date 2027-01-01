# gh-26977: shgo finds feasible Sobol points and never evaluates the function
import scipy
from scipy.optimize import LinearConstraint, shgo
print("scipy", scipy.__version__)
c = LinearConstraint([1, 1], float("-inf"), 0.2)
for keep in (False, True):
    r = shgo(lambda z: (z[0] - 0.25) ** 2 + (z[1] - 0.15) ** 2, [(0, 1)] * 2, constraints=c, sampling_method="sobol", options={"infty_constraints": keep})
    print("infty_constraints", keep, "success", r.success, "x", r.x, "fun", r.fun, "nfev", r.nfev)
