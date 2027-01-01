"""Economic model: 204 equations with pchip and max(.,0)**2; fsolve stays at the start point."""
import warnings, time
import numpy as np, scipy
from scipy.interpolate import pchip
from scipy.optimize import root, least_squares
print("scipy", scipy.__version__)
warnings.simplefilter("ignore")
def ap(x, beta, delta, r, w, kgrid, zgrid, piz):
    m = len(kgrid)
    pp1, pp2 = pchip(kgrid, x[:m]), pchip(kgrid, x[m:2*m])
    R = 1 + r - delta
    k1, k2, mu1, mu2 = x[:m], x[m:2*m], x[2*m:3*m], x[3*m:]
    def euler(z, kp, mu, pz):
        c = R*kgrid + w*z - kp
        c1 = R*kp + w*zgrid[0] - pp1(kp)
        c2 = R*kp + w*zgrid[1] - pp2(kp)
        return 1/c - np.maximum(mu, 0)**2 - beta*R*(pz[0]/c1 + pz[1]/c2)
    return np.concatenate([euler(zgrid[0], k1, mu1, piz[0]), euler(zgrid[1], k2, mu2, piz[1]),
                           np.maximum(-mu1, 0)**2 - k1, np.maximum(-mu2, 0)**2 - k2])
alpha, beta, delta, r = 0.36, 0.99, 0.025, .034
zgrid, piz = np.array([1.25, 0.75]), np.array([[0.9, 0.1], [0.1, 0.9]])
kgrid = np.concatenate((np.linspace(0, 2, 20), np.linspace(2.5, 25, 20), np.linspace(30, 200, 11)))
w = (1-alpha)*(r/alpha)**(alpha/(alpha-1))
x0 = np.concatenate([kgrid, kgrid, -np.sqrt(kgrid), -np.sqrt(kgrid)])
def f(x):
    return ap(x, beta, delta, r, w, kgrid, zgrid, piz)
print("start: max|f|", np.abs(f(x0)).max())
for m, o in [("hybr", {"xtol": 1e-12}), ("hybr", {"factor": 0.1}), ("lm", {}), ("krylov", {"maxiter": 200})]:
    t = time.time()
    try:
        s = root(f, x0, method=m, options=o)
        print(m, o, "success", s.success, "status", s.get("status"), "max|f|", np.abs(s.fun).max(),
              "moved", np.abs(s.x-x0).max(), "nfev", s.get("nfev"), f"{time.time()-t:.1f} s")
    except Exception as e:
        print(m, o, type(e).__name__, str(e)[:80])
s = least_squares(f, x0, max_nfev=500)
print("least_squares trf: max|f|", np.abs(s.fun).max(), "nfev", s.nfev, "status", s.status)
h = 1e-7
J = np.array([(f(x0 + h*e) - f(x0))/h for e in np.eye(len(x0))]).T
s = np.linalg.svd(J, compute_uv=False)
print("Jacobian at the start: size", J.shape, "zero columns", int((np.abs(J).max(axis=0) < 1e-6).sum()),
      "smallest singular values", s[-3:], "largest", s[0])
