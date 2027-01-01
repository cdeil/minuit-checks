"""SLSQP reads a gradient that is a column of a 2D array wrongly, and rejects float32 gradients (both worked up to SciPy 1.15)."""
import numpy as np
import scipy
from scipy.optimize import minimize, rosen, rosen_der

print("SciPy", scipy.__version__)
for name, jac in {
    "normal": rosen_der,
    "column of a 2D array": lambda x: np.column_stack([rosen_der(x), np.full(len(x), 1e3)])[:, 0],
    "reversed twice": lambda x: np.array(rosen_der(x)[::-1])[::-1],
    "float32": lambda x: rosen_der(x).astype(np.float32),
}.items():
    try:
        r = minimize(rosen, [-1.2, 1, 1], jac=jac, method="SLSQP")
        print(f"{name}: success {r.success}, x = {r.x}, f = {r.fun:.3g}")
    except Exception as e:
        print(f"{name}: {type(e).__name__}: {e}")
