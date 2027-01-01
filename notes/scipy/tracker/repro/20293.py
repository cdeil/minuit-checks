"""bisect with a loose tolerance: the returned point is worse than the start of the bracket."""
import scipy
from scipy.optimize import bisect
print("scipy", scipy.__version__)
def f(x):
    return x**2 - 1
a, b = 0.99, 2.0
x, r = bisect(f, a, b, xtol=0.1, full_output=True)
print("root returned", x, "f", f(x), "| f at start of bracket", f(a), "| within xtol:", abs(x-1) < 0.1)
