"""gh-26130: trust-constr accuracy with tight tolerances, calls at default tolerances, constraints and bounds."""
import numpy as np, warnings
from scipy.optimize import minimize, Bounds, LinearConstraint, NonlinearConstraint, rosen, rosen_der, rosen_hess
warnings.simplefilter("ignore")
R = minimize(lambda x: np.cos(x[0]), [2.931166344], jac=lambda x: -np.sin(x), hess=lambda x: np.array([[-np.cos(x[0])]]), method="trust-constr", options=dict(gtol=1e-15, xtol=1e-15)); print("issue: |x-pi|", abs(R.x[0]-np.pi), R.status, R.nit, R.nfev, R.njev)
def prob(r, kind):
    n = int(r.integers(1, 6)); B = r.normal(size=(n, n)); A = B@B.T+.5*np.eye(n); c = r.normal(size=n); off = r.choice([0, 1, -10, 1e3, 1e6])
    f = lambda x: off+.5*(x-c)@A@(x-c)+.1*np.sum((x-c)**4); g = lambda x: A@(x-c)+.4*(x-c)**3; h = lambda x: A+np.diag(1.2*(x-c)**2); kw = {}; best = c
    if kind == "bounds_in": kw["bounds"] = Bounds(c-2, c+3)
    if kind == "eq":
        a = r.normal(size=n); kw["constraints"] = LinearConstraint(a[None], a@c, a@c)
    if kind == "nonlin_eq": kw["constraints"] = NonlinearConstraint(lambda x: x@x, c@c, c@c, jac=lambda x: 2*x[None], hess=lambda x, v: 2*v[0]*np.eye(n))
    return f, g, h, c+r.normal(0, .8, n), kw, best
for kind in ("free", "bounds_in", "eq", "nonlin_eq"):
    for o in ({}, dict(gtol=1e-12, xtol=1e-14, maxiter=1000)):
        r = np.random.default_rng(7); D = []; st = {}; nf = ng = nh = 0
        for i in range(60):
            f, g, h, x0, kw, b = prob(r, kind)
            try: R = minimize(f, x0, jac=g, hess=h, method="trust-constr", options=o, **kw)
            except Exception as e: st[type(e).__name__] = st.get(type(e).__name__, 0)+1; continue
            D.append(np.max(abs(R.x-b))); st[R.status] = st.get(R.status, 0)+1; nf += R.nfev; ng += R.njev; nh += R.nhev
        print(kind, "tight" if o else "default", "median err %.1e 90%% %.1e max %.1e" % (np.median(D), np.quantile(D, .9), max(D)), "status", st, "nfev", nf, "njev", ng, "nhev", nh)
# noisy function: a step into a worse point must not be accepted because of a better gradient
r = np.random.default_rng(1); f = lambda x: 1e6+(x[0]-1)**2+1e-9*r.normal(); R = minimize(f, [0.], jac=lambda x: 2*(x-1), hess=lambda x: np.array([[2.]]), method="trust-constr"); print("noise", R.x, R.status, R.nfev)
# saddle/maximum: gradient gets smaller towards the maximum of cos at 0, f differs by less than roundoff
R = minimize(lambda x: 1e12+np.cos(x[0]), [.3], jac=lambda x: -np.sin(x), hess=lambda x: np.array([[-np.cos(x[0])]]), method="trust-constr"); print("offset 1e12, start at .3: x", R.x, R.status, R.nit)
R = minimize(lambda x: 1e12+np.cos(x[0]), [.3], jac=lambda x: -np.sin(x), method="trust-constr"); print("same with BFGS Hessian: x", R.x, R.status, R.nit)
