"""Part of the Powell trajectory that test_powell compares with SciPy 0.7.0."""
import numpy as np, scipy
from scipy.optimize import minimize
print("scipy", scipy.__version__)
F = np.array([[1, 1, 1], [1, 1, 0], [1, 0, 1], [1, 0, 0], [1, 0, 0]])
K = np.array([1., 0.3, 0.5])
trace = []
def func(x):
    trace.append(np.array(x))
    lp = F @ x
    return np.log(np.sum(np.exp(lp))) - K @ x
r = minimize(func, np.zeros(3), method="Powell", options={"maxiter": 1000})
ref = [[0.72949016, -0.44156936, 0.47100962], [0.72949016, -0.44156936, 0.48052496],
       [1.45898031, -0.88313872, 0.95153458], [0.72949016, -0.44156936, 0.47576729],
       [1.72949016, -0.44156936, 0.47576729]]
print("fun", r.fun, "x", r.x, "nfev", r.nfev)
d = np.abs(np.array(trace[34:39]) - ref).max()
print("trajectory [34:39], largest difference to 0.7.0:", d, "-> same" if d < 1e-6 else "-> differs")
x = r.x
print("f is flat in x[0]: change of f for x[0] + 1:", abs(func(x + [1, 0, 0]) - func(x)))
