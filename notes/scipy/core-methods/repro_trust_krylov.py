"""trust-krylov: wrong steps if the curvature along the gradient is zero.

uv run --isolated --no-project --with "scipy==1.18.1" python repro_trust_krylov.py
"""
import numpy as np
import scipy
from scipy.optimize import minimize, rosen, rosen_der, rosen_hess
from scipy.optimize._trlib import get_trlib_quadratic_subproblem

print("SciPy", scipy.__version__)
# 1. The step for min g.p + p.H.p/2, |p| <= 100. Right: about [-0.99, -99.995].
H, g = np.diag([1.0, 0.0]), np.ones(2)
sub = get_trlib_quadratic_subproblem(1e-8, 1e-6)(
    np.zeros(2), lambda x: 0.0, lambda x: g, lambda x: H, None)
print("step for a singular Hessian:", sub.solve(100.0)[0])

# 2. Rosenbrock function and gtol multiplied by a factor, or a small gtol.
for scale, gtol in ((1, 1e-4), (1, 1e-9), (1e-2, 1e-5), (1e-4, 1e-5), (1e-8, 1e-5)):
    for m in ("trust-krylov", "trust-ncg", "trust-exact"):
        r = minimize(lambda x: scale * rosen(x), [-1.2, 1], method=m,
                     jac=lambda x: scale * rosen_der(x),
                     hess=lambda x: scale * rosen_hess(x),
                     options=dict(gtol=gtol * scale))
        print(f"scale {scale:g} gtol {gtol:g}*scale {m:12s} success {r.success!s:5s} "
              f"nit {r.nit:3d} |x-1| {np.linalg.norm(r.x - 1):.1e}")
