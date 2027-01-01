"""Run the same problems through MINOS, lmfit and Sherpa.

Each problem is a list of residuals with known errors, so the target is
chi2_min + 1. Calls are counted inside the residual function.
"""

import logging
import warnings

import numpy as np
from iminuit import Minuit
from lmfit import Minimizer, Parameters, conf_interval
from scipy.optimize import brentq, least_squares
from scipy.stats import chi2
from sherpa.data import Data1D
from sherpa.estmethods import Confidence, Covariance, Projection
from sherpa.fit import Fit
from sherpa.models import ArithmeticModel, Parameter
from sherpa.optmethods import LevMar, NelderMead
from sherpa.stats import Chi2

logging.getLogger("sherpa").setLevel("CRITICAL")
inf = np.inf
rng = np.random.default_rng(1)
x = np.linspace(0, 10, 50)
noise = rng.normal(size=len(x))


def line(p):
    return p[0] + p[1] * x - (1 + 2 * x + noise)


def gauss(p, a=20):
    def f(a, m, s, c, d):
        return a * np.exp(-0.5 * ((x - m) / s) ** 2) + c + d * x

    return f(*p) - f(a, 4, 1, 5, 0.5) - noise


def peak(p):
    shape = np.exp(-0.5 * ((x - 4) / 1) ** 2)
    return p[0] * shape + p[1] - (-1.0 * shape + 5 + noise)


def two_minima(p):
    return np.array([0.9 * (p[0] ** 2 - 1), 0.5 * (p[0] + 1), p[1] - p[0], 0])


def flat(p):
    return np.array([0.9 * (p[0] - 0.7) / np.hypot(1, p[0] - 0.7), p[1] - p[0], 1, 0])


def no_events(p):
    return np.array([np.sqrt(2 * p[0] * p[1]), (p[1] - 1) / 0.1, 0, 0])


problems = {
    "straight line": (line, [0, 1], [(-inf, inf)] * 2, 0),
    "peak on a slope": (gauss, [15, 4.5, 1.5, 3, 0], [(-inf, inf)] * 5, 0),
    "width of a small peak": (lambda p: gauss(p, 3), [3, 4, 1, 5, 0.5], [(-inf, inf)] * 5, 2),
    "signal at its limit": (peak, [1, 4], [(0, inf), (-inf, inf)], 0),
    "lower minimum nearby": (two_minima, [1, 1], [(-5, 5), (-10, 10)], 0),
    "level never reached": (flat, [0.3, 0.1], [(-1e3, 1e3), (-1e4, 1e4)], 0),
    "no events observed": (no_events, [1, 1.1], [(0, 100), (0.1, 10)], 0),
}


def exact(f, start, limits, i):
    """Solve for the crossings with tight inner fits, starting at the best fit."""
    low, high = np.transpose(np.array(limits, float))
    kw = {"xtol": 1e-15, "ftol": 1e-15, "gtol": 1e-15, "x_scale": "jac"}
    eps = 1e-12
    best = least_squares(f, np.clip(start, low + eps, high - eps), bounds=(low, high), **kw)
    others = [k for k in range(len(start)) if k != i]

    def profile(v):
        def g(q):
            return f(np.insert(q, i, v))

        r = least_squares(g, best.x[others], bounds=(low[others], high[others]), **kw)
        return 2 * r.cost - 2 * best.cost - 1

    out = []
    for sign, limit in (-1, low[i]), (1, high[i]):
        v, step = best.x[i], 0.05
        while low[i] < v + sign * step < high[i] and abs(v) < 50 and profile(v + sign * step) < 0:
            v += sign * step
        end = np.clip(v + sign * step, low[i], high[i])
        out.append(brentq(profile, *sorted([v, end]), xtol=1e-12) - best.x[i] if profile(end) > 0 else None)
    return 0, *show(best.x[i], *out, f.take() * 0), None


class Counter:
    def __init__(self, f):
        self.f, self.n = f, 0

    def __call__(self, p):
        self.n += 1
        return self.f(np.asarray(p, float))

    def take(self):
        n, self.n = self.n, 0
        return n


class Residual(ArithmeticModel):
    def __init__(self, f, start, limits):
        self.f = f
        huge = 1e30
        self.p = [
            Parameter("r", f"p{k}", v, max(a, -huge), min(b, huge), max(a, -huge), min(b, huge))
            for k, (v, (a, b)) in enumerate(zip(start, limits))
        ]
        super().__init__("r", self.p)

    def calc(self, p, *args, **kwargs):
        return self.f(p)


def lm(f, start, limits, **kw):
    pars = Parameters()
    for k, (v, (a, b)) in enumerate(zip(start, limits)):
        pars.add(f"p{k}", value=v, min=a, max=b)
    return Minimizer(lambda p: f([v.value for v in p.values()]), pars, scale_covar=False, **kw)


def sh(f, start, limits, method=LevMar, errors=Confidence):
    n = len(f(start))
    model = Residual(f, start, limits)
    fit = Fit(Data1D("d", np.arange(n), np.zeros(n), np.ones(n)), model, Chi2(), method(), errors())
    return fit, model


def mi(f, start, limits):
    m = Minuit(lambda p: np.sum(f(p) ** 2), start)
    m.errordef, m.limits = 1, limits
    return m


def show(v, lo, hi, n, note=""):
    def t(e):
        return "none" if e is None else f"{e:+.4g}"

    return f"{v:.5g}", t(lo), t(hi), n, note


def minos(f, start, limits, i):
    m = mi(f, start, limits).migrad()
    nfit = f.take()
    valid = m.valid
    with warnings.catch_warnings(record=True):
        warnings.simplefilter("always")
        m.minos(i)
    e = m.merrors[m.parameters[i]]
    flags = [s for s in dir(e) if getattr(e, s) is True and "valid" not in s]
    note = f"valid={valid} lower={e.lower_valid} upper={e.upper_valid} {' '.join(flags)}"
    return nfit, *show(m.values[i], e.lower, e.upper, f.take(), note), m.errors[i]


def lmfit_ci(f, start, limits, i):
    mini = lm(f, start, limits)
    res = mini.minimize()
    nfit = f.take()
    name = f"p{i}"
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        ci = conf_interval(mini, res, p_names=[name], sigmas=[1], prob_func=lambda old, new: chi2.cdf(new.chisqr - old.chisqr, 1))
    v = res.params[name].value
    c = ci[name]
    lo = c[0][1] - v if len(c) == 3 else None
    hi = c[-1][1] - v if len(c) == 3 else None
    return nfit, *show(v, lo, hi, f.take(), "; ".join(str(a.message)[:60] for a in w)), res.params[name].stderr


def sherpa(method, optimizer=LevMar):
    def run(f, start, limits, i):
        fit, model = sh(f, start, limits, optimizer, method)
        f.take()
        if "parallel" in fit.estmethod.config:
            fit.estmethod.parallel = False
        fit.fit()
        nfit = f.take()
        v0 = model.p[i].val
        msgs = []

        class Keep(logging.Handler):
            def emit(self, record):
                if record.levelno >= logging.WARNING:
                    msgs.append(record.getMessage().split("\n")[0][:60])

        log = logging.getLogger("sherpa")
        h = Keep()
        log.addHandler(h)
        log.setLevel("WARNING")
        log.propagate = False
        old = log.handlers
        log.handlers = [h]
        try:
            r = fit.est_errors(parlist=[model.p[i]])
            v = r.parvals[0]
            lo, hi = r.parmins[0], r.parmaxes[0]
        except Exception as e:
            msgs.append(f"{type(e).__name__}: {e}")
            v, lo, hi = v0, None, None
        log.handlers = old
        log.setLevel("CRITICAL")
        note = "; ".join(dict.fromkeys(msgs))
        if v != v0:
            note = f"value was {v0:.4g}; " + note
        return nfit, *show(v, lo, hi, f.take(), note), None

    return run


methods = {
    "first crossing": exact,
    "MINOS": minos,
    "lmfit conf_interval": lmfit_ci,
    "Sherpa conf": sherpa(Confidence),
    "Sherpa proj": sherpa(Projection),
    "Sherpa covar": sherpa(Covariance),
    "Sherpa conf, neldermead": sherpa(Confidence, NelderMead),
}

if __name__ == "__main__":
    for name, (func, start, limits, i) in problems.items():
        print(f"\n{name}")
        for label, run in methods.items():
            try:
                nfit, v, lo, hi, n, note, err = run(Counter(func), start, limits, i)
                err = "" if err is None else f"err={err:.4g}"
                print(f"  {label:24s} fit {nfit:5d}  value {v:>10s} {lo:>10s} {hi:>10s}  calls {n:6d}  {err} {note}")
            except Exception as e:
                print(f"  {label:24s} {type(e).__name__}: {e}")
