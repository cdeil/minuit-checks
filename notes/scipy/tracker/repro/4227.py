"""fsolve: start at 45 gives a wrong root with status 1 (root is 57.11177009)."""
import warnings
import numpy as np, scipy
from scipy.optimize import fsolve
print("scipy", scipy.__version__)
warnings.simplefilter("ignore")
def f(U):
    return 9.889*(1-np.exp((U/60-1)*(-2.403)/(-0.167))) - 4.964*(1-np.exp((U/80-1)*(-2.369)/(-0.125)))
for x0 in (50., 45., 30., 10.):
    for factor in (100, 1):
        x, info, ier, msg = fsolve(f, [x0], xtol=1e-6, maxfev=100, factor=factor, full_output=True)
        print("start", x0, "factor", factor, "x", x, "f", info["fvec"], "ier", ier, msg.replace("\n", "")[:45])
