"""Newton / secant on log(x) started at 3: the step leaves the domain of the function."""
import warnings
import numpy as np, scipy
from scipy.optimize import newton, root_scalar
print("scipy", scipy.__version__)
warnings.simplefilter("ignore")
for x0 in (2., 3., 10.):
    try:
        print("secant start", x0, "->", newton(np.log, x0))
    except RuntimeError as e:
        print("secant start", x0, "RuntimeError:", e)
    try:
        print("newton start", x0, "->", newton(np.log, x0, fprime=lambda x: 1/x))
    except RuntimeError as e:
        print("newton start", x0, "RuntimeError:", e)
r = root_scalar(np.log, x0=3., fprime=lambda x: 1/x, method="newton")
print("root_scalar newton: converged", r.converged, "root", r.root)
