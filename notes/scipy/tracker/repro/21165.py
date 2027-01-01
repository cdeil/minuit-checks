"""Calls of f per iteration in root_scalar(method='newton') when no derivative is given."""
import scipy
from scipy.optimize import root_scalar
print("scipy", scipy.__version__)
calls = []
def f(x):
    calls.append(x)
    return x**3 - 1
r = root_scalar(f, x0=10, method="newton")
print("iterations", r.iterations, "function_calls reported", r.function_calls, "real", len(calls))
