"""Small checks of lmfit, Sherpa and iminuit: limits, call limits, NaN, contours."""

import logging
import warnings

import numpy as np
from iminuit.cost import poisson_chi2
from intervals import Counter, Residual, gauss, lm, mi, peak, sh, two_minima
from lmfit import Minimizer, Parameter, Parameters, conf_interval2d
from sherpa.data import Data1D
from sherpa.fit import Fit
from sherpa.optmethods import LevMar, NelderMead
from sherpa.plot import RegionProjection
from sherpa.stats import CStat

logging.getLogger("sherpa").setLevel("CRITICAL")
warnings.simplefilter("ignore")
inf = np.inf


print("== start exactly at the limit, minimum at 3")
for limits in (0, 10), (0, inf):
    f = Counter(lambda p: np.array([p[0] - 3, p[1] - p[0], 0]))
    box = [limits, (-inf, inf)]
    r = lm(f, [0, 0], box).minimize()
    print(limits, "lmfit", r.params["p0"].value, r.success, r.errorbars, r.message, f.take())
    fit, model = sh(f, [0, 0], box)
    f.take()
    r = fit.fit()
    print(limits, "Sherpa", r.parvals[0], r.succeeded, f.take())
    m = mi(f, [0, 0], box).migrad()
    print(limits, "iminuit", m.values[0], m.valid, f.take())

print("== round trip of a value next to a limit")
for lo, hi, v in (0, 1e9, 1.5), (0, 1e9, 1e-3), (0, inf, 1e-12), (1e8, inf, 1e8 + 1e-3):
    p = Parameter("p", value=v, min=lo, max=hi)
    print((lo, hi), v, "->", float(p.from_internal(p.setup_bounds())))

print("== error of a parameter close to its limit: exact error is 1")
for dist in 1, 0.1, 0.01, 1e-4:
    f = Counter(lambda p: np.array([p[0] - dist, p[1] - 1, 0]))
    box = [(0, 100), (-inf, inf)]
    r = lm(f, [1.5, 0], box).minimize()
    fit, model = sh(f, [1.5, 0], box)
    s = fit.fit()
    cov = None if s.covar is None else np.sqrt(np.diag(s.covar))[0]
    m = mi(f, [1.5, 0], box).migrad()
    m.hesse()
    print(
        dist,
        "lmfit",
        r.params["p0"].stderr,
        "Sherpa",
        cov,
        "iminuit",
        m.errors[0],
        "from covariance",
        m.covariance[0, 0] ** 0.5,
        m.valid,
    )

print("== signal at its limit in Sherpa: statistic after the fit, exact is the one of iminuit")
f = Counter(peak)
box = [(0, inf), (-inf, inf)]
for method in LevMar, NelderMead:
    fit, model = sh(f, [1, 4], box, method)
    r = fit.fit()
    print(method.__name__, r.statval, r.parvals, r.param_warnings)
m = mi(f, [1, 4], box).migrad()
print("iminuit", m.fval, tuple(m.values))

print("== call limit of 20, far too small")
f = Counter(gauss)
start, box = [5, 6.5, 2.5, 3, 0], [(-inf, inf)] * 5
fit, model = sh(f, start, box)
fit.method.maxfev = 20
f.take()
r = fit.fit()
print("Sherpa levmar", r.succeeded, r.message, r.nfev, f.take(), r.statval)
r = lm(f, start, box, max_nfev=20).minimize()
print("lmfit", r.success, r.aborted, r.message, r.nfev, f.take(), r.chisqr)
m = mi(f, start, box).migrad(ncall=20, iterate=1)
print("iminuit", m.valid, m.fmin.has_reached_call_limit, m.fmin.nfcn, f.take(), m.fval)
m = mi(f, start, box).migrad()
print("iminuit, no limit", m.valid, m.fmin.nfcn, f.take(), m.fval)

print("== reported calls against real ones")
r = lm(f, start, box).minimize()
print("lmfit leastsq", r.nfev, f.take())
r = lm(f, start, box).minimize("least_squares")
print("lmfit least_squares", r.nfev, f.take())
r = lm(f, start, box).minimize("nelder")
print("lmfit nelder", r.nfev, f.take())
for method in LevMar, NelderMead:
    fit, model = sh(f, start, box, method)
    f.take()
    r = fit.fit()
    print("Sherpa", method.__name__, r.nfev, f.take())

print("== log(x) with a start at 8, so the first step goes below 0")
f = Counter(lambda p: np.array([np.log(p[0]) if p[0] > 0 else np.nan, p[1] - 1, 0]))
for policy in "raise", "propagate", "omit":
    try:
        r = lm(f, [8, 0], [(-inf, inf)] * 2, nan_policy=policy).minimize()
        print("lmfit", policy, r.params["p0"].value, r.success, r.message)
    except ValueError as e:
        print("lmfit", policy, "ValueError", str(e)[:70])
fit, model = sh(f, [8, 0], [(-1e3, 1e3)] * 2)
r = fit.fit()
print("Sherpa levmar", r.parvals, r.succeeded, r.message, r.statval)
m = mi(f, [8, 0], [(-inf, inf)] * 2).migrad()
print("iminuit", m.values[0], m.valid)

print("== contours, calls of the function")
for name, f0, start, i, j in ("peak", gauss, [15, 4.5, 1.5, 3, 0], 0, 2), ("two minima", two_minima, [1, 1], 0, 1):
    f, box = Counter(f0), [(-inf, inf)] * len(start)
    m = mi(f, start, box).migrad()
    f.take()
    for size in 20, 100:
        pts = m.mncontour(i, j, cl=1 - np.exp(-0.5), size=size)
        print(name, "iminuit", size, len(pts), f.take(), *(pts[:, 0].min(), pts[:, 0].max()) if len(pts) else ())
    mini = lm(f, start, box)
    r = mini.minimize()
    f.take()
    a, b, g = conf_interval2d(mini, r, f"p{i}", f"p{j}", 10, 10)
    print(name, "lmfit 10x10", f.take(), "lowest", np.nanmin(g))
    fit, model = sh(f, start, box)
    fit.fit()
    f.take()
    reg = RegionProjection()
    reg.prepare(nloop=(10, 10), numcores=1)
    reg.calc(fit, model.p[i], model.p[j])
    print(name, "Sherpa 10x10", f.take(), "best", fit.calc_stat(), "lowest", reg.y.min())

print("== C statistic with a prediction of 0 in a bin with events")


class Yield(Residual):
    def calc(self, p, *args, **kwargs):
        return np.array([p[0], 0.0, 1.0])


for data in ([5.0, 3.0, 1.0], [5.0, 0.0, 1.0]):
    model = Yield(lambda p: np.zeros(3), [4.0], [(0, 100)])
    fit = Fit(Data1D("d", np.arange(3), np.array(data)), model, CStat(), NelderMead())
    print(data, fit.calc_stat(), fit.fit().parvals)
for n in 1e12, 1e16:
    model = Residual(lambda p: np.array([p[0]]), [n * (1 + 1e-5)], [(0, 1e20)])
    fit = Fit(Data1D("d", np.arange(1), np.array([n])), model, CStat(), NelderMead())
    print("large count", n, fit.calc_stat(), "series", n * 1e-10)

print("== lmfit: start exactly at a limit with other methods, minimum at 3")
for method in "nelder", "lbfgsb", "bfgs", "cg", "powell", "least_squares":
    for hi in 10, inf:
        f = Counter(lambda p: np.array([p[0] - 3, p[1] - p[0], 0]))
        r = lm(f, [0, 0], [(0, hi), (-inf, inf)], calc_covar=False).minimize(method)
        print(method, hi, f"{r.params['p0'].value:.6g}", r.success)

print("== Sherpa: errors for a bad fit")
fit, model = sh(lambda p: 3 * gauss(p), [20, 4, 1, 5, 0.5], [(-inf, inf)] * 5)
r = fit.fit()
try:
    fit.estmethod.parallel = False
    print(fit.est_errors())
except Exception as e:
    print(f"{r.rstat:.2f}", type(e).__name__, e)

print("== constraints between parameters")
pars = Parameters()
pars.add("a", value=1, min=0)
pars.add("b", value=1)
pars.add("total", expr="a + b")
t = np.linspace(0, 1, 20)
y = 3 + 2 * t + np.random.default_rng(2).normal(size=20)
r = Minimizer(lambda p: p["a"] + p["b"] * t - y, pars, scale_covar=False).minimize()
c = r.covar
print("lmfit total", r.params["total"].value, r.params["total"].stderr, "by hand", c.sum() ** 0.5)

print("== iminuit: signal at its limit, errors attribute and covariance")
m = mi(Counter(peak), [1, 4], [(0, inf), (-inf, inf)]).migrad()
m.hesse()
m.minos("x0")
print(m.errors[0], m.covariance[0, 0] ** 0.5, m.merrors["x0"].upper)
print("== iminuit.cost: prediction of 0 in a bin with 3 events, large counts")
for mu in 0, 1e-300, 1e-25, 1e-3:
    print(mu, poisson_chi2(np.array([5.0, 3, 1]), np.array([4.0, mu, 1])))
for n in 1e12, 1e16:
    print(n, poisson_chi2(np.array([n]), np.array([n * (1 + 1e-5)])), "series", n * 1e-10)
