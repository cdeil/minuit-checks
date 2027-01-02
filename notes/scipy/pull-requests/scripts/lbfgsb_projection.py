"""L-BFGS-B stops with success at a point that is not a minimum, next to a bound (source: src/lbfgsb.c, projection of the Newton point)."""
import numpy as np
from scipy.optimize import minimize
for A, c, x0, s in (([[8, -3], [-3, 2]], [1, -1], [2, 1], [1.375, 0]), ([[2, 3], [3, 5]], [-1, 3], [2, 1], [0, 2.4])):
    A, c = np.array(A), np.array(c)
    R = minimize(lambda x: .5*(x-c)@A@(x-c), x0, jac=lambda x: A@(x-c), method="L-BFGS-B", bounds=[(0, None)]*2)
    print("x", R.x, "minimum", s, "success", R.success, R.message)
