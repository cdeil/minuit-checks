"""trust-constr: success with a large barrier parameter, far from the solution.

The documentation of barrier_tol says that it only stops below barrier_tol (1e-8).
uv run --isolated --no-project --with "scipy==1.18.1" python repro_trust_barrier.py
"""
import numpy as np
import scipy
from scipy.optimize import Bounds, minimize

print("SciPy", scipy.__version__)
# minimize 2 x for x >= 0, solution x = 0
for x0 in (0.5, 2.6):
    r = minimize(lambda x: 2 * x[0], [x0], jac=lambda x: np.array([2.0]),
                 hess=lambda x: np.zeros((1, 1)), bounds=Bounds(0, np.inf),
                 method="trust-constr")
    print(f"x0 {x0}: x {r.x[0]:.2e}, success {r.success}, {r.message} "
          f"optimality {r.optimality:.1e}, barrier_parameter {r.barrier_parameter:.1e}")
