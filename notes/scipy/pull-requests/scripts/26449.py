"""gh-26416: exact trust region step of least_squares (trf). Issue cases, the case of gh-26966, and a check of the subproblem against a dense reference."""
import numpy as np, warnings
from scipy.optimize import least_squares
from scipy.optimize._lsq.common import solve_lsq_trust_region
warnings.simplefilter("ignore")
J = np.diag([1., 0]); t = np.array([1e-3, 0])
R = least_squares(lambda x: J@(x-t), np.zeros(2), jac=lambda x: J, tr_solver="exact", x_scale=1.); print("issue: nfev", R.nfev, "x", R.x)
for s in (2e-4, 2e-3, 2e-2, 1.):
    for dt in (np.float32, np.float64):
        for loss in ("linear", "soft_l1"):
            R = least_squares(lambda x: (s*(x-1)).astype(dt), [0.], loss=loss, method="trf"); print("gh-26966 like", s, dt.__name__, loss, "x", R.x[0], "nfev", R.nfev, "status", R.status)
r = np.random.default_rng(0); worst = 0; outside = 0; notconv = 0; iters = 0; neg = 0; n_ = 20000
for i in range(n_):
    n = r.integers(1, 6); m = r.integers(1, 8); A = r.normal(size=(m, n))*10**r.uniform(-4, 4, n); f = r.normal(size=m)*10**r.uniform(-3, 3)
    if r.random() < .3 and n > 1: A[:, 0] = A[:, 1]
    U, s, Vt = np.linalg.svd(A, full_matrices=False); D = 10**r.uniform(-4, 4)
    try: p, a, it = solve_lsq_trust_region(n, m, U.T@f, s, Vt.T, D)
    except Exception as e: notconv += 1; continue
    if not np.all(np.isfinite(p)): notconv += 1; continue
    outside += np.linalg.norm(p) > D*(1+1e-9); iters += it; neg += a < 0
    # reference by bisection on log(alpha)
    uf = U.T@f; suf = s*uf; P = lambda a: np.linalg.norm(suf/(s**2+a))
    keep = s > 1e-13*s[0]; gn = np.linalg.norm(uf[keep]/s[keep])
    if gn <= D: red = .5*np.sum(uf[keep]**2)
    else:
        lo, hi = -700., 700.
        for _ in range(200):
            mid = (lo+hi)/2
            if P(np.exp(mid)) > D: lo = mid
            else: hi = mid
        q = -suf/(s**2+np.exp(hi)); red = -(q@suf+.5*np.sum((s*q)**2))
    got = -(p@(A.T@f)+.5*np.sum((A@p)**2)); loss = 1-got/red if red > 0 else 0; worst = max(worst, loss); 
    if loss > .05: notconv += 1
print("random subproblems", n_, "worst loss of predicted decrease", worst, "bad (>5%, nan, error)", notconv, "outside", outside, "iterations", iters, "alpha<0", neg)
