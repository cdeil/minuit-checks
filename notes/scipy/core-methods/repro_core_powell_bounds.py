"""Powell with bounds reports success far from the minimum if a parameter is small.

The docs call xtol a relative error, but the bounded line search uses it as an
absolute one. It also never evaluates the point it starts from, so the result can
be worse than the start.
"""
import scipy
from scipy.optimize import minimize

print(scipy.__version__)
print("size    bounds        x / size    f       success  calls   (minimum: 3, f = 1, start: 1, f = 5)")
for size in (1, 1e-4, 1e-5, 1e-6, 1e-7):
    for name, bounds in (("none", None), ("[0, inf]", [(0, None)]), ("[0, 10 size]", [(0, 10 * size)])):
        r = minimize(lambda x: (x[0] / size - 3) ** 2 + 1, [size], method="Powell", bounds=bounds)
        print(f"{size:<7g} {name:13} {r.x[0] / size:<11.4g} {r.fun:<7.4g} {r.success}     {r.nfev}")
