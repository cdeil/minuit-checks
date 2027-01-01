"""trust-constr: the tangential step leaves the null space of the constraints.

uv run --isolated --no-project --with "scipy==1.18.1" python repro_trust_cg_box.py
"""
import numpy as np
import scipy
from scipy.optimize._trustregion_constr.projections import projections
from scipy.optimize._trustregion_constr.qp_subproblem import projected_cg

print("SciPy", scipy.__version__)
A = np.array([[0.0, -2, 1]])
Z, _, Y = projections(A)
x, info = projected_cg(np.diag([2.0, 3, 5]), np.array([-6.0, 2, 7]), Z, Y,
                       np.zeros(1), 3.0, np.array([-0.5, -1.5, -0.5]), np.full(3, np.inf))
print("step", x, " A @ step, must be 0:", A @ x)
