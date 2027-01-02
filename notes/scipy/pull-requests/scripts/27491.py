"""Newton-CG when f no longer changes in double precision: offsets, other dimensions, maxima."""
import numpy as np, warnings
from scipy.optimize import minimize, rosen, rosen_der, rosen_hess
warnings.simplefilter("ignore")
for off in (0, 1e3, 1e6, 1e9, 1e12):
    for n in (1, 2, 5):
        for xt in (1e-5, 1e-10):
            r = np.random.default_rng(0); ok = good = nf = ng = 0
            for i in range(100):
                x0 = r.uniform(-2, 2, n)
                if n == 1: f = lambda x: off+(x[0]-1)**2+.1*(x[0]-1)**4; g = lambda x: 2*(x-1)+.4*(x-1)**3; h = lambda x: np.array([[2+1.2*(x[0]-1)**2]])
                else: f = lambda x: off+rosen(x); g = rosen_der; h = rosen_hess
                R = minimize(f, x0, jac=g, hess=h, method="Newton-CG", options=dict(xtol=xt, maxiter=2000)); ok += R.success; good += np.max(abs(g(R.x))) < 1e-5; nf += R.nfev; ng += R.njev
            print("offset %g n %d xtol %g" % (off, n, xt), "success", ok, "gradient<1e-5", good, "nfev", nf, "njev", ng)
for x0 in (.3, 1e-3):
    R = minimize(lambda x: 1e12+np.cos(x[0]), [x0], jac=lambda x: -np.sin(x), hess=lambda x: np.array([[-np.cos(x[0])]]), method="Newton-CG"); print("cos with offset 1e12 from", x0, R.x, R.success, R.nit)
