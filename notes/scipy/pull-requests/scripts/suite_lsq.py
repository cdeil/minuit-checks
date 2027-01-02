"""Ordinary least squares fits: one line per run, to compare two SciPy versions."""
import warnings, numpy as np
from scipy.optimize import least_squares
warnings.simplefilter("ignore")
t = np.linspace(0, 3, 30); rn = np.random.default_rng(0)
ye = 3*np.exp(-1.3*t)+.5+rn.normal(0, .05, 30); yg = 2*np.exp(-.5*((t-1.5)/.4)**2)+.3+rn.normal(0, .05, 30)
P = {"exp3": (lambda p: p[0]*np.exp(-p[1]*t)+p[2]-ye, [3, 1.3, .5], 1.),
 "gauss4": (lambda p: p[0]*np.exp(-.5*((t-p[1])/p[2])**2)+p[3]-yg, [2, 1.5, .4, .3], .4),
 "rosen": (lambda x: np.array([10*(x[1]-x[0]**2), 1-x[0]]), [1, 1], 2.),
 "powell_singular": (lambda x: np.array([x[0]+10*x[1], 5**.5*(x[2]-x[3]), (x[1]-2*x[2])**2, 10**.5*(x[0]-x[3])**2]), [0]*4, 3.),
 "under": (lambda x: np.array([x[0]+x[1]*x[2]-2, x[1]-x[2]**2]), [1, 1, 1], 2.),
 "redundant": (lambda p: p[0]*p[1]*np.exp(-p[2]*t)-ye+.5, [1.7, 1.7, 1.3], 1.),
 "one": (lambda x: np.array([np.exp(x[0])-2, x[0]**2]), [.6], 2.)}
for b in (0, 1):
    for loss in ("linear", "soft_l1"):
        for xs in (1.0, "jac"):
            for k, (f, c, w) in P.items():
                r = np.random.default_rng(5)
                for i in range(20):
                    c_ = np.array(c, float); x0 = c_+r.normal(0, w, len(c)); kw = {}
                    if b: kw["bounds"] = (c_-4*w, c_+.5*w); x0 = np.clip(x0, c_-3.9*w, c_+.45*w)
                    R = least_squares(f, x0, method="trf", x_scale=xs, loss=loss, max_nfev=2000, **kw)
                    print(f"trf-b{b}-{loss}-{xs}", k, i, R.status, R.nfev, R.njev, R.success, "0", "%.9g" % R.cost)
