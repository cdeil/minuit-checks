"""gh-24193, gh-23944: minimize with float32 input. Success, accuracy and dtypes for combinations of x0 and function dtype."""
import numpy as np, warnings
from scipy.optimize import minimize
warnings.simplefilter("ignore")
A = np.diag([1., 10, 100]); c = np.array([1., 2, 3])
for m in ("BFGS", "CG", "L-BFGS-B", "Nelder-Mead", "SLSQP", "TNC", "Powell", "COBYLA", "trust-constr", "Newton-CG"):
    for xd, fd in ((np.float32, np.float32), (np.float32, np.float64), (np.float64, np.float32), (np.float16, np.float16), (int, np.float64), (np.float64, np.float64)):
        for jac in (None, 1):
            if m == "Newton-CG" and jac is None: continue
            r = np.random.default_rng(0); ok = 0; E = []; nf = 0; err = {}
            for i in range(30):
                f = lambda x: fd(.5*np.sum((x-c)*(np.diag(A)*(x-c)))+1); g = lambda x: (np.diag(A)*(np.asarray(x)-c)).astype(fd)
                x0 = (c+r.normal(0, 2, 3)).astype(xd)
                try: R = minimize(f, x0, jac=g if jac else None, method=m)
                except Exception as e: err[type(e).__name__] = err.get(type(e).__name__, 0)+1; continue
                ok += R.success; E.append(np.max(abs(R.x-c))); nf += R.nfev
            print(m, "x0", np.dtype(xd).name, "f", np.dtype(fd).name, "jac" if jac else "no jac", "| success", ok, "median err %.1e" % np.median(E) if E else "", "nfev", nf, "x", R.x.dtype if E else "", "fun", getattr(R.fun, "dtype", type(R.fun)) if E else "", err or "")
