"""Same cause as 24032: derphi0 of the Armijo search is set to -phi0, not to the slope."""
import numpy as np, scipy
from scipy.optimize import root, _nonlin
print("scipy", scipy.__version__)
A = np.array([[0., 10.], [10., 0.]])
b = np.array([1., 1.])
def func(x):
    return A @ x + b
orig = _nonlin.scalar_search_armijo
seen = []
def spy(phi, phi0, derphi0, *args, **kw):
    h = 1e-7
    seen.append((derphi0, (phi(h, store=False) - phi0) / h))
    return orig(phi, phi0, derphi0, *args, **kw)
_nonlin.scalar_search_armijo = spy
r = root(func, [0, 0], method="broyden1")
print("success", r.success, "nit", r.nit)
for used, true in seen[:4]:
    print(f"slope used {used:.6g}   true slope {true:.6g}")
