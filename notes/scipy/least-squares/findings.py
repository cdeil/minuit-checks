"""One small reproducer for each finding. Needs scipy, lmfit, iminuit."""
import warnings
import lmfit
import numpy as np
import scipy
from iminuit import Minuit
from iminuit.cost import LeastSquares
from scipy.optimize import curve_fit, least_squares

warnings.simplefilter("ignore")
np.set_printoptions(precision=4, linewidth=150)
print("scipy", scipy.__version__, "lmfit", lmfit.__version__)
inf = np.inf
x = np.linspace(0, 5, 60)
noise = np.random.default_rng(1).normal(size=60)


def fit(label, f, x, y, p0, unit=1.0, shift=0.0, **kw):
    p, c, info, _, status = curve_fit(f, x, y, p0=p0, full_output=True, **kw)
    err = np.sqrt(np.diag(c))
    print(f"  {label:24s}", (p - shift) / unit, "+-", err / unit,
          "status", status, "nfev", info["nfev"], "chi2", f"{(info['fvec'] ** 2).sum():.6g}")


def decay(x, a, tau):
    return a * np.exp(-x / tau)


print("1 small parameter: lifetime of 1.5 ns in seconds, printed in ns")
xs, u = x * 1e-9, np.array([1, 1e-9])
y = decay(x, 2, 1.5) + 0.05 * noise
fit("lm", decay, xs, y, u, u)
fit("bounds", decay, xs, y, u, u, bounds=(0, inf))
fit("bounds, x_scale='jac'", decay, xs, y, u, u, bounds=(0, inf), x_scale="jac")
fit("bounds, diff_step", decay, xs, y, u, u, bounds=(0, inf), x_scale=u, diff_step=1.5e-8)

print("2 pcov: amplitude 1e9, rate 1e-9, in units of these")
f = lambda x, a, b: a * np.exp(-b * x)
u = np.array([1e9, 1e-9])
y = f(x, 2, 0.7) + 0.05 * noise
fit("lm", f, x * 1e9, y * 1e9, u, u)
fit("trf", f, x * 1e9, y * 1e9, u, u, method="trf", x_scale=u, diff_step=1.5e-8)

print("3 a parameter without effect")
for m in "lm", "trf", "dogbox":
    fit(m, lambda x, a, b: a * x, x, 2 * x + 0.1 * noise, [1, 1], method=m)

print("4 start at zero on the bounds, solution 3, 4")
for b in (0, inf), (-1, inf):
    r = least_squares(lambda p: p - [3, 4], [0, 0], bounds=b)
    print("  bounds", b, r.x, "success", r.success, "status", r.status, "nfev", r.nfev)

print("5 data in units of 1e-9: gtol is absolute")
u = np.array([1e-9, 1])
for m in "lm", "trf":
    fit(m, f, x, y * 1e-9, u, u, method=m)

print("6 one large parameter: E + a exp(-x / tau), E = 1e8, a = 10, tau = 2, error 0.01")
g = lambda x, E, a, tau: E + a * np.exp(-x / tau)
y8 = g(x, 1e8, 10, 2) + 0.01 * noise
s = 0.01 * np.ones(60)
for m in "lm", "trf":
    fit(m, g, x, y8, [1e8, 8, 0.5], shift=np.array([1e8, 0, 0]), sigma=s, method=m)
m = Minuit(LeastSquares(x, y8, s, g), 1e8, 8, 0.5).migrad()
print("  migrad", np.array(m.values) - [1e8, 0, 0], m.valid, "chi2", m.fval)

print("7 peak of width 1.2 far from zero")
peak = lambda x, a, mu, s: a * np.exp(-0.5 * ((x - mu) / s) ** 2)
for c in 1e5, 1e6, 1e8:
    xc = c + np.linspace(-5, 5, 100)
    yc = peak(xc, 10, c + 0.3, 1.2) + 0.1 * np.random.default_rng(3).normal(size=100)
    p0, sh = [5, c - 0.5, 2], np.array([0, c, 0])
    print("  centre", c)
    fit("curve_fit lm", peak, xc, yc, p0, shift=sh, sigma=0.1 * np.ones(100))
    pars = lmfit.create_params(a=p0[0], mu=p0[1], s=p0[2])
    r = lmfit.minimize(lambda p: (peak(xc, *p.valuesdict().values()) - yc) / 0.1, pars)
    print("  lmfit leastsq           ", np.array(list(r.params.valuesdict().values())) - sh, r.success, r.chisqr)
    m = Minuit(LeastSquares(xc, yc, 0.1, peak), *p0)
    m.errors = [1, 1, 1]
    m.migrad()
    print("  migrad                  ", np.array(m.values) - sh, "valid", m.valid, "accurate", m.accurate, m.fval)

print("8 callback of dogbox with a robust loss: is fun the residual at x?")
F = lambda p: np.array([10 * (p[1] - p[0] ** 2), 1 - p[0]])
for meth in "trf", "dogbox":
    ok = []
    least_squares(F, [-1.5, 2], method=meth, loss="soft_l1", max_nfev=6,
                  callback=lambda intermediate_result: ok.append(
                      np.allclose(intermediate_result.fun, F(intermediate_result.x))))
    print("  ", meth, ok)

print("9 lmfit: start on a bound with an analytical Jacobian, solution 3, 2")
J = lambda p: np.array([np.ones(60), x]).T
for hi in inf, 10:
    for D in None, J:
        q = lmfit.Parameters()
        q.add("a", 0, min=0, max=hi)
        q.add("b", 1)
        r = lmfit.Minimizer(lambda p: p["a"] + p["b"] * x - (3 + 2 * x + 0.05 * noise), q).leastsq(Dfun=D)
        print("  max", hi, "Dfun", D is not None, list(r.params.valuesdict().values()), r.success, r.chisqr)

print("10 lmfit: conf_interval does not use scale_covar=False (10 points, error known)")
x1 = np.linspace(0, 5, 10)
y1 = f(x1, 2, 0.7) + 0.2 * np.random.default_rng(1).normal(size=10)
q = lmfit.create_params(a=1, b=1)
mini = lmfit.Minimizer(lambda p: (f(x1, p["a"].value, p["b"].value) - y1) / 0.2, q, scale_covar=False)
r = mini.minimize()
ci = lmfit.conf_interval(mini, r, sigmas=[1])["b"]
m = Minuit(LeastSquares(x1, y1, 0.2, f), 1, 1).migrad().minos()
print("  stderr", r.params["b"].stderr, "conf_interval", ci[0][1] - ci[1][1], ci[2][1] - ci[1][1],
      "MINOS", m.merrors["b"].lower, m.merrors["b"].upper)

print("11 dogbox reports a point that is not a minimum. Linear, 2 parameters, solution 2.5, 0 with cost 0")
A = np.array([[2.0, -3], [-2, 2]])
for meth in "trf", "dogbox":
    r = least_squares(lambda p: A @ p - [5, -5], [1, 1], jac=lambda p: A, bounds=(0, inf), method=meth)
    print("  ", meth, r.x, "cost", r.cost, "success", r.success, r.message)
