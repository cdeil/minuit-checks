# gh-26880: shgo leaves the bounds with four local methods and reports success
import scipy
from scipy.optimize import shgo
print("scipy", scipy.__version__)
for m in ("COBYLA", "Nelder-Mead", "Powell", "trust-constr", "SLSQP", "L-BFGS-B", "TNC", "COBYQA"):
    r = shgo(lambda x: (x[0] - 2.0) ** 2, [(0.0, 1.0)], minimizer_kwargs={"method": m})
    print(f"{m:13s} success {r.success} x {r.x[0]:.6g} (bounds [0, 1]) fun {r.fun:.3g}")
