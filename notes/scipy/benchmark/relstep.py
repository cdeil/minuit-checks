"""The option finite_diff_rel_step has no effect in Minuit.scipy without a gradient, since SciPy ignores it for jac=None."""
import numpy as np
from iminuit import Minuit
from scipy.optimize import minimize
seen = []
def f(p):
    seen.append(p[0]); return float((p[0] - 1) ** 2)
for opt in ({}, {"finite_diff_rel_step": 1e-3}, {"eps": 1e-3}):
    seen.clear(); m = Minuit(f, np.array([3.0])); m.strategy = 0; m.scipy(method="BFGS", options=opt); a = seen[1] - seen[0]
    seen.clear(); minimize(f, [3.0], method="BFGS", options=opt); b = seen[1] - seen[0]
    seen.clear(); minimize(f, [3.0], method="BFGS", options=opt, jac="2-point"); print(opt, "first step: Minuit.scipy %.1e, SciPy %.1e, SciPy with jac='2-point' %.1e" % (a, b, seen[1] - seen[0]))
