"""njev of root(method='hybr'/'lm') against the real number of Jacobian calls."""
import numpy as np, scipy
from scipy import optimize
print("scipy", scipy.__version__)
calls = {"f": 0, "j": 0}
def fun(x):
    calls["f"] += 1
    return [x[0] + 0.5*(x[0]-x[1])**3 - 1.0, 0.5*(x[1]-x[0])**3 + x[1]]
def jac(x):
    calls["j"] += 1
    d = 1.5*(x[0]-x[1])**2
    return np.array([[1+d, -d], [-d, 1+d]])
for method in ["hybr", "lm"]:
    calls.update(f=0, j=0)
    s = optimize.root(fun, [0, 0], jac=jac, method=method)
    print(method, "nfev", s.nfev, "real", calls["f"], "| njev", s.njev, "real", calls["j"])
calls.update(f=0, j=0)
i = optimize.fsolve(fun, [0, 0], fprime=jac, full_output=True)[1]
print("fsolve", "nfev", i["nfev"], "real", calls["f"], "| njev", i["njev"], "real", calls["j"])
calls.update(f=0, j=0)
i = optimize.leastsq(fun, [0, 0], Dfun=jac, full_output=True)[2]
print("leastsq", "nfev", i["nfev"], "real", calls["f"], "| njev", i["njev"], "real", calls["j"])
