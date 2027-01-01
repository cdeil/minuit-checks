"""SciPy issue 23161: the gradient in the report is wrong by a factor 2 in one term. With the correct one all versions agree."""
import numpy as np
import scipy
from scipy.optimize import check_grad, fmin_l_bfgs_b

print("SciPy", scipy.__version__)
for k in (2, 4):
    f = lambda x: 10 * (x[1] - x[0] ** 2) ** 2 + (1 - x[0]) ** 2
    g = lambda x: np.array([-k * 10 * x[0] * (x[1] - x[0] ** 2) - 2 * (1 - x[0]), 20 * (x[1] - x[0] ** 2)])
    x, fun, d = fmin_l_bfgs_b(f, np.array([-1.0, 1.0]), fprime=g, factr=0)
    print(f"factor {k}: check_grad at (0.5, 1) {check_grad(f, g, np.array([0.5, 1])):.2g}, x = {x}, f = {fun:.3g}, calls {d['funcalls']}")
