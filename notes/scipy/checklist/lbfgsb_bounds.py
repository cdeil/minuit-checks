"""L-BFGS-B next to bounds: false success and number of calls. Run with two builds and compare."""
import numpy as np, scipy
from scipy.optimize import minimize, lsq_linear, rosen, rosen_der
print(scipy.__version__)
def quad(seed, cond):
    rng = np.random.default_rng(seed); n = rng.integers(2, 9)
    q = np.linalg.qr(rng.normal(size=(n, n)))[0]
    R = np.sqrt(np.geomspace(1, cond, n))[:, None] * q.T
    return R, rng.normal(size=n) * 2, rng.uniform(0, 2, n)
for cond in (1, 1e3, 1e5):
    bad = fail = calls = 0
    for seed in range(1000):
        R, c, x0 = quad(seed, cond); A = R.T @ R
        f = lambda x: 0.5 * (x - c) @ A @ (x - c)
        r = minimize(f, x0, jac=lambda x: A @ (x - c), method="L-BFGS-B", bounds=[(0, None)] * len(c))
        best = lsq_linear(R, R @ c, (0, np.inf), method="bvls", tol=1e-14).cost
        calls += r.nfev; fail += not r.success
        bad += bool(r.success and r.fun - best > 1e-3 * max(best, 1e-3))
    print(f"quadratic, condition {cond:g}: success at a wrong point {bad}, no success {fail}, calls {calls}")
for name, lo, hi in (("no bounds", None, None), ("upper bound 0.8", None, 0.8), ("box -0.5..1.5", -0.5, 1.5)):
    calls = bad = 0
    for seed in range(300):
        rng = np.random.default_rng(seed); n = rng.integers(2, 11); x0 = rng.uniform(-0.5, 0.8, n)
        r = minimize(rosen, x0, jac=rosen_der, method="L-BFGS-B", bounds=None if lo is hi else [(lo, hi)] * n)
        g = rosen_der(r.x); p = r.x - g
        if hi is not None: p = np.clip(p, -np.inf if lo is None else lo, hi)
        calls += r.nfev; bad += bool(r.success and np.max(np.abs(p - r.x)) > 1e-1)
    print(f"Rosenbrock, {name}: success with a projected gradient above 0.1: {bad}, calls {calls}")
