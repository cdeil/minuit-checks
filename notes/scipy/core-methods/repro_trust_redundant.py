"""trust-constr: success at a wrong point if one equality constraint is redundant.

uv run --isolated --no-project --with "scipy==1.18.1" python repro_trust_redundant.py
"""
import warnings

import numpy as np
import scipy
from scipy.optimize import LinearConstraint, minimize

print("SciPy", scipy.__version__)
rng = np.random.default_rng(0)
for sparse in (False, True):
    bad = silent = 0
    for _ in range(200):
        a = rng.normal(size=(1, 5)) * 10 ** rng.uniform(-2, 3)
        A = np.vstack([a, rng.normal() * a])  # the same constraint twice
        b = A @ rng.normal(size=5)
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            r = minimize(lambda x: x @ x / 2, rng.normal(size=5), jac=lambda x: x,
                         hess=lambda x: np.eye(5), method="trust-constr",
                         constraints=LinearConstraint(A, b, b),
                         options=dict(sparse_jacobian=sparse))
        wrong = r.success and abs(r.x - a[0] * b[0] / (a[0] @ a[0])).max() > 1e-4
        bad += wrong
        silent += wrong and not any("Singular" in str(i.message) for i in w)
    print(f"sparse {sparse}: {bad} of 200 wrong with success=True, {silent} without a warning")
