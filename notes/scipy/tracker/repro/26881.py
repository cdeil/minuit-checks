# gh-26881: shgo replaces minimizer_kwargs['constraints'] by the global constraints
import scipy
from scipy.optimize import shgo
print("scipy", scipy.__version__)
pos = {"type": "ineq", "fun": lambda x: x[0]}
up = {"type": "ineq", "fun": lambda x: 0.75 - x[0]}
for name, c in (("local only", None), ("plus a global one", [pos])):
    r = shgo(lambda x: (x[0] - 2.0) ** 2, [(0, 1)], constraints=c, minimizer_kwargs={"constraints": [pos, up]})
    print(f"{name:18s} success {r.success} x {r.x[0]:.6g} (must be 0.75) fun {r.fun:.6g}")
