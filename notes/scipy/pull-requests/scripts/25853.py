"""gh-22377: curve_fit with one data point. Shapes of sigma, methods, with and without jac."""
import numpy as np, warnings
from scipy.optimize import curve_fit
warnings.simplefilter("ignore")
f = lambda x, a: a*x**2; j = lambda x, a: (x*x)[:, None]
for name, s in (("2.0", 2.), ("[2]", [2.]), ("[[4]]", [[4.]]), ("0-d", np.array(2.)), ("[[-4]]", [[-4.]]), ("[[0]]", [[0.]])):
    for m in ("lm", "trf", "dogbox"):
        for jac in (None, j):
            try: p, c = curve_fit(f, [3.], [144.], p0=[3.], sigma=s, absolute_sigma=True, jac=jac, method=m); print(name, m, bool(jac), p[0], c[0, 0], "expected 0.0493827")
            except Exception as e: print(name, m, bool(jac), type(e).__name__, e)
x = np.linspace(1, 2, 5); y = 3*x**2
for name, s in (("scalar", .1), ("[.1]", [.1]), ("[[.1]]", [[.1]]), ("(1,5)", np.full((1, 5), .1)), ("(5,5)", np.eye(5)*.01), ("vector", np.full(5, .1))):
    for jac in (None, j):
        try: p, c = curve_fit(f, x, y, p0=[1.], sigma=s, absolute_sigma=True, jac=jac); print("5 points", name, bool(jac), p[0], c[0, 0])
        except Exception as e: print("5 points", name, bool(jac), type(e).__name__, e)
