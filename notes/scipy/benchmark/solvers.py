"""One function for all minimizers, with counters that do not rely on the solver."""

import os
import time
import zlib

import lmfit
import numpy as np
from iminuit import Minuit
from scipy.optimize import Bounds, least_squares, minimize

GOAL = 2e-4  # MIGRAD stops if the estimated distance to the minimum is below this
SECONDS = float(os.environ.get("FIT_SECONDS", 20))  # limit for one fit
clock = time.thread_time if os.environ.get("CLOCK") == "cpu" else time.perf_counter
LEVELS = ("1e-1", "1e-3", "1e-5", "1e-7")
NO_LIMITS = ("CG", "BFGS", "Newton-CG", "dogleg", "trust-ncg", "trust-krylov", "trust-exact", "lm")
LSQ = ("lm", "trf", "trf-scaled", "dogbox", "lmfit")
MINUIT = ("migrad0", "migrad1", "migrad2", "simplex", "simplex+migrad")
DERIVATIVE_FREE = ("Nelder-Mead", "Powell", "COBYLA", "COBYQA")
GRADIENT = ("CG", "BFGS", "L-BFGS-B", "TNC", "SLSQP", "trust-constr")
HESSIAN = ("Newton-CG", "trust-constr", "dogleg", "trust-ncg", "trust-krylov", "trust-exact")


class Budget(Exception):
    pass


class Tap:
    """Count calls, add noise, and note when the minimum is reached for the first time."""

    def __init__(self, fit, budget, noise=0.0):
        self.fit, self.budget, self.noise = fit, budget, noise
        self.n = self.ng = self.nh = 0
        self.seconds, self.reached = 0.0, {}
        with np.errstate(all="ignore"):
            self.f0 = float(fit.f(fit.x0))
        # accuracy levels: absolute, or a fraction of the way from the start to the minimum
        self.open = {"fit": fit.ref + fit.goal}
        if np.isfinite(self.f0) and self.f0 > fit.ref:
            self.open |= {t: fit.ref + float(t) * (self.f0 - fit.ref) for t in LEVELS}
        self.stop = time.perf_counter() + SECONDS

    def factor(self, x):
        if not self.noise:
            return 1.0
        # the same point always gives the same noise, like rounding does
        return 1 + self.noise * np.random.default_rng(zlib.crc32(np.asarray(x, float).tobytes())).normal()

    def count(self, v, t):
        self.n += 1
        self.seconds += clock() - t
        # values below the minimum exist only where a likelihood is not defined
        if v > self.fit.ref - self.fit.goal:
            for level in [k for k, target in self.open.items() if v <= target]:
                self.reached[level] = self.n, self.ng
                del self.open[level]
        if self.n > self.budget or time.perf_counter() > self.stop:
            raise Budget

    def f(self, x, *_):
        t = clock()
        v = self.fit.f(x)
        self.count(v, t)
        return v * self.factor(x)

    def r(self, x, *_):
        t = clock()
        v = self.fit.r(x)
        self.count(v @ v, t)
        return v * self.factor(x) ** 0.5

    def g(self, x, *_):
        t = clock()
        v = self.fit.g(x)
        self.ng += 1
        self.seconds += clock() - t
        return v

    def h(self, x, *_):
        t = clock()
        v = self.fit.h(x)
        self.nh += 1
        self.seconds += clock() - t
        return v

    def j(self, x, *_):
        t = clock()
        v = self.fit.j(x)
        self.ng += 1
        self.seconds += clock() - t
        return v


def limits_of(name, budget):
    """Options that set the same call limit for all solvers."""
    if name in ("Nelder-Mead", "Powell"):
        return {"maxiter": budget, "maxfev": budget}
    if name == "L-BFGS-B":
        return {"maxiter": budget, "maxfun": budget}
    if name == "TNC":
        return {"maxfun": budget}
    if name == "COBYQA":
        return {"maxiter": budget, "maxfev": budget}
    return {"maxiter": budget}


def tolerances(name, setting, fit):
    """Stopping options. "matched" aims at the goal of MIGRAD and uses the true errors."""
    if setting == "matched":
        err = fit.err if fit.err is not None else np.ones(len(fit.x0))
        rel = GOAL / max(abs(fit.ref), 1)
        gtol = 2 * np.sqrt(GOAL / len(err)) / err.max()
        size = 0.01 * err.min()
        return {
            "Nelder-Mead": {"fatol": GOAL, "xatol": 1e300}, "Powell": {"ftol": rel}, "CG": {"gtol": gtol},
            "BFGS": {"gtol": gtol}, "L-BFGS-B": {"ftol": rel, "gtol": gtol}, "TNC": {"ftol": GOAL},
            "SLSQP": {"ftol": GOAL}, "trust-constr": {"gtol": gtol}, "COBYLA": {"tol": size},
            "COBYQA": {"final_tr_radius": size}, "lsq": {"ftol": rel},
        }.get(name, {})  # fmt: skip
    if setting == "tight":
        return {
            "Nelder-Mead": {"fatol": 1e-6, "xatol": 1e-6}, "Powell": {"ftol": 1e-6, "xtol": 1e-6}, "CG": {"gtol": 1e-7},
            "BFGS": {"gtol": 1e-7}, "L-BFGS-B": {"ftol": 2.2e-11, "gtol": 1e-7}, "TNC": {"ftol": 1e-10, "xtol": 1e-10, "gtol": 1e-10},
            "SLSQP": {"ftol": 1e-8}, "trust-constr": {"gtol": 1e-10, "xtol": 1e-10}, "COBYLA": {"tol": 1e-6},
            "COBYQA": {"final_tr_radius": 1e-8}, "lsq": {"ftol": 1e-10, "xtol": 1e-10},
        }.get(name, {})  # fmt: skip
    return {}


def finite(lo, hi):
    return lo is not None and bool(np.any(np.isfinite(lo)) or np.any(np.isfinite(hi)))


def inverse(h):
    try:
        return np.linalg.inv(h)
    except np.linalg.LinAlgError:
        return None


def call(name, tap, fit, setting, budget, known_noise, step=None):
    """Return parameters, success as claimed by the solver, covariance, message."""
    lim = finite(fit.lo, fit.hi)
    x0, grad = fit.x0, tap.g if fit.g else None
    base, _, method = name.partition(":")
    if base in MINUIT or base in ("M0", "M1"):
        m = Minuit(tap.f, x0, grad=grad)
        if lim:
            m.limits = list(zip(fit.lo, fit.hi))
        if setting == "tight":
            m.tol = 1e-3
        if known_noise:
            m.precision = tap.noise
        ncall = None if setting == "own" else budget
        if base in ("M0", "M1"):
            m.strategy = int(base[1])
            m.scipy(method=method, ncall=ncall)
        elif base.startswith("migrad"):
            m.strategy = int(base[-1])
            m.migrad(ncall=ncall)
        else:
            m.simplex(ncall=ncall)
            if base == "simplex+migrad":
                m.migrad(ncall=ncall)
        cov = None if m.covariance is None or base == "simplex" else np.array(m.covariance)
        return np.array(m.values), m.valid, cov, ""
    if base in LSQ:
        tol = tolerances("lsq", setting, fit)
        if base == "lmfit":
            par = lmfit.Parameters()
            for i, v in enumerate(x0):
                par.add(f"p{i}", v, **({"min": fit.lo[i], "max": fit.hi[i]} if lim else {}))
            names = list(par)
            kw = {"Dfun": lambda q: tap.j(np.array([q[k].value for k in names]))} if fit.j and fit.g else {}
            if known_noise:
                kw["epsfcn"] = tap.noise
            r = lmfit.minimize(
                lambda q: tap.r(np.array([q[k].value for k in names])), par,
                scale_covar=False, max_nfev=None if setting == "own" else budget, **tol, **kw,
            )  # fmt: skip
            return np.array([r.params[k].value for k in names]), r.success, getattr(r, "covar", None), str(r.message)
        kw = {"x_scale": "jac"} if base == "trf-scaled" else {}
        if known_noise:
            kw["diff_step"] = tap.noise**0.5
        if step is not None:
            kw["diff_step"] = step
        r = least_squares(
            tap.r, x0, jac=tap.j if fit.g else "2-point", method=base.split("-")[0],
            bounds=(fit.lo, fit.hi) if lim else (-np.inf, np.inf), max_nfev=None if setting == "own" else budget, **tol, **kw,
        )  # fmt: skip
        return r.x, r.success, inverse(r.jac.T @ r.jac), r.message
    options = {} if setting == "own" else limits_of(base, budget)
    options |= tolerances(base, setting, fit)
    if known_noise and base in GRADIENT:
        options["finite_diff_rel_step"] = tap.noise**0.5
    if step is not None and base in GRADIENT:
        options["finite_diff_rel_step"] = step
    jac = grad if base not in DERIVATIVE_FREE else None
    if "finite_diff_rel_step" in options:
        jac = "2-point"  # without this SciPy ignores the option
    r = minimize(
        tap.f, x0, method=base, jac=jac,
        hess=tap.h if method == "h" else None, bounds=Bounds(fit.lo, fit.hi) if lim else None, options=options,
    )  # fmt: skip
    cov = None
    if "hess_inv" in r:
        h = r.hess_inv
        cov = 2 * (h.todense() if hasattr(h, "todense") else h)
    elif base in ("dogleg", "trust-ncg", "trust-krylov", "trust-exact"):
        cov = inverse(r.hess / 2)
    return r.x, r.success, cov, str(r.message)


def scaled_by_start(fit):
    """Let the solver work with parameters divided by their start values."""
    s = np.where(fit.x0 != 0, np.abs(fit.x0), 1.0)
    out = type(fit)(lambda q: fit.f(q * s), fit.x0 / s, ref=fit.ref, goal=fit.goal)
    if fit.g:
        out.g = lambda q: fit.g(q * s) * s
    if fit.r:
        out.r, out.j = lambda q: fit.r(q * s), (lambda q: fit.j(q * s) * s) if fit.j else None
    if fit.lo is not None:
        out.lo, out.hi = fit.lo / s, fit.hi / s
    return out, s


def solve(name, fit, setting="default", noise=0.0, variant=""):
    """Run one solver and score it. variant: "x0" scales by the start, "eps" tells the noise,
    "step" gives finite differences a step of 3 % of the true error."""
    full = name + ("/" + variant if variant else "")
    if (full, setting, fit.g is not None) in DONE:
        return {"skip": True, "ms": 0, "model_ms": 0, "calls": 1}
    n = len(fit.x0)
    budget = 2000 + 1000 * n
    work, s = scaled_by_start(fit) if variant == "x0" else (fit, 1.0)
    tap = Tap(work, budget, noise)
    step = 0.03 * fit.err / np.maximum(np.abs(fit.x0), 1e-10) if variant == "step" else None
    t = clock()
    try:
        with np.errstate(all="ignore"):
            x, ok, cov, message = call(name, tap, work, setting, budget, variant == "eps" and noise > 0, step)
    except Budget:
        x, ok, cov, message = fit.x0 / s, False, None, "budget"
    except Exception as e:  # noqa: BLE001 - a solver that raises has failed
        x, ok, cov, message = fit.x0 / s, False, None, f"{type(e).__name__}: {e}"[:120]
    ms = 1e3 * (clock() - t)
    x = np.asarray(x, float) * s
    with np.errstate(all="ignore"):
        v = (fit.value or fit.f)(x) if np.all(np.isfinite(x)) else np.inf
    row = {
        "solver": full, "setting": setting, "gradient": fit.g is not None, "n": n, "claim": bool(ok), "fval": float(v), "ref": float(fit.ref), "f0": tap.f0, "goal": fit.goal,
        "calls": tap.n, "grads": tap.ng, "hess": tap.nh, "reached": tap.reached, "ms": ms, "model_ms": 1e3 * tap.seconds, "message": message[:120],
    }  # fmt: skip
    if fit.err is not None:
        row["dx"] = float(np.max(np.abs(x - fit.xref) / fit.err))
        if cov is not None:
            e = np.sqrt(np.diag(cov).clip(0)) * s
            row["err"] = (e / fit.err).tolist()
    if ok and abs(v - fit.ref) > fit.goal:
        row["drop"] = float(v - polish(fit, x, v))
    if finite(fit.lo, fit.hi):
        row["outside"] = float(np.max(np.maximum(fit.lo - x, x - fit.hi)))
    return row


def polish(fit, x, v):
    """Continue with strict local fits. If the value does not drop, x is a local minimum."""
    tap = Tap(fit, 50000)
    lim = finite(fit.lo, fit.hi)
    for strategy in (2, 0):
        try:
            m = Minuit(tap.f, np.clip(x, fit.lo, fit.hi) if lim else x)
            if lim:
                m.limits = list(zip(fit.lo, fit.hi))
            m.strategy, m.tol = strategy, 1e-3
            m.migrad(ncall=20000)
            v = min(v, (fit.value or fit.f)(np.array(m.values)))
        except (Budget, ValueError, RuntimeError):
            pass
    return v


# name: what the solver needs and can do
SOLVERS = {
    **{s: {"kind": "minuit", "limits": True, "gradient": s.startswith("migrad")} for s in MINUIT},
    **{s: {"kind": "derivative-free", "limits": True, "gradient": False} for s in DERIVATIVE_FREE},
    **{s: {"kind": "gradient", "limits": s not in NO_LIMITS, "gradient": True} for s in GRADIENT},
    **{f"{s}:h": {"kind": "hessian", "limits": s not in NO_LIMITS, "gradient": True} for s in HESSIAN},
    **{s: {"kind": "least squares", "limits": s not in NO_LIMITS, "gradient": True} for s in LSQ},
}


ONLY = None
DONE = set()  # (solver, setting, with gradient) that exist already


def can(name, fit):
    if ONLY and name not in ONLY.split(","):
        return False
    base = name.partition(":")[0]
    method = name.partition(":")[2] if base in ("M0", "M1") else base
    if base in LSQ and fit.r is None:
        return False
    return not (method in NO_LIMITS and finite(fit.lo, fit.hi))
