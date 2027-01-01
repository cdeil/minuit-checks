"""Random use of every compiled entry point of scipy.optimize.

    python fuzz.py run <solver|all> <first seed> <number of seeds>   (parent, one child per block)
    python fuzz.py one <solver> <seed>                               (one case, for a debugger)
    python fuzz.py summary <log files...>                            (distinct sanitizer reports)
"""
import collections
import faulthandler
import glob
import os
import re
import signal
import subprocess
import sys
import warnings

import numpy as np


# NEW=1 leaves out the inputs of the defects that are already known, so that they
# do not hide others: see README.md.
NEW = bool(os.environ.get("NEW"))


class Stop(Exception):
    pass


def pick(r, *a):
    return a[r.integers(len(a))]


def layout(r, a):
    """The same numbers in another memory layout or type."""
    k = r.integers(14)
    a = np.asarray(a)
    if k == 0 and a.ndim:
        b = np.full((a.size, 2), 1e3)
        b[:, 0] = a.ravel()
        return b[:, 0].reshape(a.shape) if a.ndim == 1 else a
    if k == 1:
        return a.astype("f4")
    if k == 2:
        return a.astype(a.dtype.newbyteorder())
    if k == 3:
        a = a.copy()
        a.flags.writeable = False
        return a
    if k == 4:
        return a.tolist()
    if k == 5 and a.ndim == 1:
        return a[::-1].copy()[::-1]
    if k == 6 and a.ndim == 2:
        return np.asfortranarray(a)
    return a


def start(r, n):
    k = r.integers(12)
    x = r.normal(size=n)
    if k == 0:
        x[:] = 0
    elif k == 1 and n:
        x[r.integers(n)] = np.nan
    elif k == 2 and n:
        x[r.integers(n)] = pick(r, np.inf, -np.inf)
    elif k == 3:
        x *= 1e300
    elif k == 4:
        x *= 1e-300
    elif k == 5:
        x = np.round(x * 3)
    return x


def bounds(r, n, finite=False):
    lo, hi = np.sort(r.normal(size=(2, n)) * pick(r, 1.0, 5.0, 1e-8, 1e10), axis=0)
    if not finite:
        for i in range(n):
            k = r.integers(7)
            if k == 0:
                lo[i] = -np.inf
            elif k == 1:
                hi[i] = np.inf
            elif k == 2:
                lo[i], hi[i] = -np.inf, np.inf
            elif k == 3:
                lo[i] = hi[i]
    k = r.integers(30)
    if n and k == 0:
        lo[:] = hi
    elif n and k == 1:
        lo[r.integers(n)] = np.nan
    elif n and k == 2:
        lo[0], hi[0] = np.inf, np.inf
    return lo, hi


class Fun:
    """An objective with gradient that misbehaves in a random way after some calls."""

    def __init__(self, r, n, m=None):
        self.r, self.n, self.m, self.calls = r, n, m, 0
        self.kind = pick(r, "quad", "quad", "rosen", "const", "linear", "exp", "abs", "noise", "log")
        self.bad = pick(r, *["no"] * 8, "nan", "inf", "-inf", "raise", "type", "shape", "mutate", "keep", "resize", "buffer", "reenter")
        self.when = int(r.integers(1, 12))
        self.grad_bad = pick(r, *["no"] * 6, "layout", "short", "long", "nan", "inf", "column", "buffer")
        if NEW and self.grad_bad in ("short", "layout"):
            self.grad_bad = "no"
        if NEW and self.bad == "keep" and m is not None:
            self.bad = "no"
        self.A = r.normal(size=(m or n, n))
        self.b = r.normal(size=m or n)
        self.kept = []
        self.buf = np.zeros(m or n)
        self.gbuf = np.zeros(n)
        self.limit = int(pick(r, 50, 300, 2000))
        self.solver = None

    def _enter(self, x):
        self.calls += 1
        if self.calls > self.limit:
            raise Stop("limit")
        active = self.calls >= self.when
        if active and isinstance(x, np.ndarray):
            if self.bad == "mutate" and x.flags.writeable:
                x *= 1.5
            elif self.bad == "keep":
                self.kept.append(x)
            elif self.bad == "resize":
                try:
                    x.resize((3 * x.size + 1,), refcheck=False)
                    x.resize((self.n,), refcheck=False)
                except ValueError:
                    pass
            elif self.bad == "reenter" and self.solver:
                s, self.solver = self.solver, None
                try:
                    s()
                except Exception:
                    pass
        return active

    def value(self, x):
        x = np.array(x, dtype=float).ravel()
        q = self.A @ x - self.b if x.size == self.n else np.zeros(1)
        k = self.kind
        if k == "quad":
            return float(q @ q), 2 * self.A.T @ q
        if k == "rosen" and self.n > 1:
            g = np.zeros_like(x)
            g[:-1] = -400 * x[:-1] * (x[1:] - x[:-1] ** 2) - 2 * (1 - x[:-1])
            g[1:] += 200 * (x[1:] - x[:-1] ** 2)
            return float(np.sum(100 * (x[1:] - x[:-1] ** 2) ** 2 + (1 - x[:-1]) ** 2)), g
        if k == "const":
            return 1.0, np.zeros_like(x)
        if k == "linear":
            return float(x.sum()), np.ones_like(x)
        if k == "exp":
            return float(np.exp(x * 50).sum()), 50 * np.exp(x * 50)
        if k == "noise":
            return float(self.r.normal()), self.r.normal(size=x.size)
        if k == "log":
            return float(np.log(x).sum()), 1 / x
        return float(np.abs(x).sum()), np.sign(x)

    def result(self, f, active):
        if not active:
            return f
        if self.bad in ("nan", "inf", "-inf"):
            return f * 0 + float(self.bad) if np.ndim(f) else float(self.bad)
        if self.bad == "raise":
            raise KeyError("from the callback")
        if self.bad == "type":
            return pick(self.r, None, "text", 1j, [], {}, object())
        if self.bad == "shape":
            return pick(self.r, np.zeros(self.n + 1), np.zeros(0), np.zeros((2, 2)), [1, [2]])
        return f

    def f(self, x, *a):
        active = self._enter(x)
        return self.result(self.value(x)[0], active)

    def g(self, x, *a):
        g = self.value(x)[1]
        k = self.grad_bad
        if k == "layout":
            return layout(self.r, g)
        if k == "short":
            return g[: max(0, self.n - 1 - int(self.r.integers(3)))].copy()
        if k == "long":
            return np.r_[g, g, 1.0]
        if k in ("nan", "inf"):
            g[:1] = float(k)
        if k == "column":
            return g[:, None]
        if k == "buffer" and g.size == self.n:
            self.gbuf[:] = g
            return self.gbuf
        return g

    def res(self, x, *a):
        active = self._enter(x)
        x = np.array(x, dtype=float).ravel()
        if self.kind in ("exp", "log"):
            q = np.exp(np.clip(self.A @ x, -700, 800)) - 2
        elif self.kind == "const":
            q = np.ones(self.A.shape[0])
        elif self.kind == "noise":
            q = self.r.normal(size=self.A.shape[0])
        else:
            q = self.A @ x - self.b + 0.1 * np.sin(self.A @ x)
        if self.bad == "buffer":
            self.buf[:] = q
            q = self.buf
        return self.result(q, active)

    def jac(self, x, *a):
        J = self.A * (1 + 0.1 * np.cos(self.A @ np.array(x, dtype=float).ravel()))[:, None]
        if self.grad_bad == "layout":
            return layout(self.r, J)
        if self.grad_bad == "short":
            return J[:, :1]
        if self.grad_bad == "nan":
            J[:1] = np.nan
        return J

    def callback(self, *a, **k):
        x = a[0] if a else None
        if self.bad == "raise" and self.r.integers(3) == 0:
            raise KeyError("from the callback")
        if isinstance(x, np.ndarray):
            self._enter(x)
            self.calls -= 1


def dim(r, big=200):
    return int(pick(r, 0, 1, 1, 2, 2, 3, 3, 4, 5, 7, 10, 17, big))


def minimize_args(r, n):
    F = Fun(r, n)
    kw = {}
    if r.integers(3):
        kw["jac"] = F.g
    if r.integers(3):
        lo, hi = bounds(r, n)
        kw["bounds"] = list(zip(lo, hi))
    if r.integers(3) == 0:
        kw["callback"] = F.callback
    return F, start(r, n), kw


def run_minimize(r, method, opts, constraints=None, n=None):
    from scipy.optimize import minimize
    n = dim(r) if n is None else n
    F, x0, kw = minimize_args(r, n)
    if constraints:
        kw["constraints"] = constraints(r, n)
    x0 = layout(r, x0)
    F.solver = lambda: minimize(F.f, np.ones(n), method=method, options=opts, **kw)
    out = minimize(F.f, x0, method=method, options=opts, **kw)
    return out, F


def lbfgsb(r):
    o = {}
    if r.integers(2):
        o["maxcor"] = int(pick(r, 1, 2, 3, 10, 50, 300, 0))
    if r.integers(3) == 0:
        o["maxls"] = int(pick(r, 1, 2, 20, 1000))
    if r.integers(3) == 0:
        o["ftol"] = float(pick(r, 0, 1e-30, 1, np.nan, np.inf, -1))
    if r.integers(3) == 0:
        o["gtol"] = float(pick(r, 0, 1e-30, 1, np.nan, -1))
    if r.integers(4) == 0:
        o["maxiter"] = int(pick(r, 0, 1, 10**9))
    return run_minimize(r, "L-BFGS-B", o)


def slsqp_cons(r, n):
    out = []
    for _ in range(r.integers(0, 4)):
        k = int(pick(r, 1, 1, 2, 3, n, 2 * n, n + 5, 40, 0))
        A, b = r.normal(size=(k, n)), r.normal(size=k)
        t = r.integers(8)
        if t == 0 and k > 1:
            A[1] = A[0]
        if t == 1:
            A[:] = 0
        if t == 2 and k:
            b[0] = pick(r, np.nan, np.inf)
        c = dict(type=pick(r, "eq", "ineq", "ineq"), fun=lambda x, A=A, b=b: A @ np.asarray(x, dtype=float) - b)
        if r.integers(2):
            c["jac"] = lambda x, A=A: layout(r, A)
        if k == 1 and r.integers(2):
            c = dict(type=c["type"], fun=lambda x, A=A, b=b: (A @ x - b)[0])
        out.append(c)
    if NEW and sum(np.size(c["fun"](np.zeros(n))) for c in out if c["type"] == "eq") > n:
        for c in out:
            c["type"] = "ineq"
    return out


def slsqp(r):
    o = {}
    if r.integers(3) == 0:
        o["maxiter"] = int(pick(r, 0, 1, 3, 10**6))
    if r.integers(3) == 0:
        o["ftol"] = float(pick(r, 0, 1e-30, 1, np.nan, -1))
    return run_minimize(r, "SLSQP", o, slsqp_cons, n=dim(r, 40))


def tnc(r):
    o = {}
    for k, v in dict(maxCGit=(0, 1, -1, 1000), eta=(-1, 0, 0.5, 2), stepmx=(0, 1, 1e300), accuracy=(0, 1, 1e-300),
                     rescale=(-1, 0, 1, 1e9), maxfun=(0, 1, 5, 10**9), minfev=(0, -np.inf, 1e300, np.nan), xtol=(0, -1, 1), ftol=(0, -1), gtol=(0, -1)).items():
        if r.integers(4) == 0:
            o[k] = pick(r, *v)
    n = dim(r)
    if r.integers(4) == 0:
        o["scale"] = np.abs(r.normal(size=n)) * (r.integers(4, size=n) > 0)
    if r.integers(4) == 0:
        o["offset"] = r.normal(size=n)
    for k in ("scale", "offset"):
        if k in o and r.integers(4) == 0:
            b = np.full((n, 3), 1e3)
            b[:, 1] = o[k]
            o[k] = b[:, 1]
    return run_minimize(r, "TNC", o, n=n)


def trust_krylov(r):
    from scipy.optimize import minimize
    n = max(1, dim(r, 60))
    F = Fun(r, n)
    H = r.normal(size=(n, n))
    H = pick(r, H + H.T, H @ H.T, -H @ H.T, np.zeros((n, n)), np.diag(r.normal(size=n)), np.full((n, n), np.nan), np.diag(np.full(n, np.inf)))
    o = {}
    if r.integers(3) == 0:
        o["inexact"] = bool(r.integers(2))
    if r.integers(3) == 0:
        o["initial_trust_radius"] = float(pick(r, 1e-10, 1, 1e10))
        o["max_trust_radius"] = float(pick(r, 1e-9, 10, 1e12))
    kw = dict(hess=lambda x: H) if r.integers(2) else dict(hessp=lambda x, p: H @ p)
    return minimize(F.f, start(r, n), jac=F.g, method="trust-krylov", options=o, **kw), F


def leastsq(r):
    from scipy.optimize import leastsq
    n = dim(r, 60)
    F = Fun(r, n, int(max(0, n + pick(r, -1, 0, 0, 1, 5, 100))))
    kw = dict(full_output=bool(r.integers(2)))
    if r.integers(2):
        kw["Dfun"] = F.jac
        if r.integers(3) == 0:
            kw["Dfun"] = lambda x: np.asarray(F.jac(x)).T
            kw["col_deriv"] = True
    if r.integers(3) == 0:
        kw["diag"] = np.abs(start(r, max(0, n + int(pick(r, 0, 0, 0, -1 + NEW, 1)))))
    for k, v in dict(ftol=(0, 1, np.nan), xtol=(0, 1, np.nan), gtol=(0, 1, -1), maxfev=(0, 1, -5, 10**9), epsfcn=(0, 1, -1, 1e-30), factor=(0, 1e-5, 100, 1e300)).items():
        if r.integers(5) == 0:
            kw[k] = pick(r, *v)
    F.solver = lambda: leastsq(F.res, np.ones(n), **kw)
    return leastsq(F.res, layout(r, start(r, n)), **kw), F


def fsolve(r):
    from scipy.optimize import fsolve
    n = dim(r, 60)
    F = Fun(r, n)
    kw = dict(full_output=bool(r.integers(2)))
    if r.integers(2):
        kw["fprime"] = F.jac
        kw["col_deriv"] = bool(r.integers(2))
    elif r.integers(2):
        kw["band"] = tuple(int(pick(r, 0, 1, 2, n, n + 3, 1000, -1)) for _ in range(2))
    if r.integers(3) == 0:
        kw["diag"] = np.abs(start(r, max(0, n + int(pick(r, 0, 0, 0, -1 + NEW, 1)))))
    for k, v in dict(xtol=(0, 1, np.nan), maxfev=(0, 1, -5, 10**9), epsfcn=(0, 1, -1), factor=(0, 1e-5, 100, 1e300)).items():
        if r.integers(5) == 0:
            kw[k] = pick(r, *v)
    F.solver = lambda: fsolve(F.res, np.ones(n), **kw)
    return fsolve(F.res, layout(r, start(r, n)), **kw), F


def zeros(r):
    from scipy.optimize import bisect, brenth, brentq, ridder
    F = Fun(r, 1)
    s = pick(r, bisect, brenth, brentq, ridder)
    a, b = pick(r, (-1, 1), (0, 0), (1, -1), (-np.inf, np.inf), (0, np.nan), (-1e308, 1e308), (-5, 7))
    g = pick(r, lambda x: x, lambda x: x**3 - 0.1, np.sign, lambda x: 1 / x if x else 0.5, lambda x: x * 1e300, lambda x: x * 1e-320, lambda x: (x + 0j) ** 0.5 if x < 0 else x)
    kw = dict(maxiter=int(pick(r, 1, 2, 100, 1000)), full_output=bool(r.integers(2)), disp=bool(r.integers(2)))
    if r.integers(3) == 0:
        kw["xtol"] = float(pick(r, 1e-300, 1e-12, 1, np.nan, np.inf))

    def f(x, *args):
        active = F._enter(x)
        return F.result(g(x), active)
    F.solver = lambda: s(f, a, b, **kw)
    return s(f, a, b, args=tuple(range(r.integers(3))), **kw), F


def lsap(r):
    from scipy.optimize import linear_sum_assignment
    m, n = dim(r, 60), dim(r, 60)
    c = r.normal(size=(m, n)) if r.integers(2) else r.integers(0, 3, size=(m, n)).astype(float)
    if c.size:
        k = r.integers(8)
        if k < 3:
            c.flat[r.integers(c.size, size=pick(r, 1, c.size))] = (np.nan, np.inf, -np.inf)[k]
        if k == 3:
            c *= 1e308
    return linear_sum_assignment(layout(r, c), maximize=bool(r.integers(2))), None


def direct(r):
    from scipy.optimize import direct
    n = dim(r, 40)
    F = Fun(r, n)
    F.limit = 5000
    lo, hi = bounds(r, n, finite=True)
    kw = {}
    for k, v in dict(eps=(0, 1e-4, 1, -1, np.nan), maxfun=(0, 1, 10, 500, 20000), maxiter=(0, 1, 2, 1000, 3000), vol_tol=(0, 1e-16, 1), len_tol=(0, 1e-6, 1), f_min=(0, -1e300, np.nan, np.inf), f_min_rtol=(0, 1e-4, 1)).items():
        if r.integers(3) == 0:
            kw[k] = pick(r, *v)
    if r.integers(3) == 0:
        kw["callback"] = F.callback
    kw["locally_biased"] = bool(r.integers(2))
    F.solver = lambda: direct(F.f, list(zip(lo, hi)), **kw)
    return direct(F.f, list(zip(lo, hi)), **kw), F


def isotonic(r):
    from scipy.optimize import isotonic_regression
    n = max(int(NEW), dim(r))
    y = pick(r, r.normal(size=n), np.zeros(n), start(r, n))
    w = None if r.integers(2) else np.abs(r.normal(size=max(0, n + int(pick(r, 0, 0, 1)))))
    return isotonic_regression(layout(r, y), weights=w if w is None else layout(r, w), increasing=bool(r.integers(2))), None


def nnls(r):
    from scipy.optimize import nnls
    m, n = dim(r, 40), dim(r, 40)
    A = r.normal(size=(m, n)) if r.integers(2) else r.integers(-1, 2, size=(m, n)).astype(float)
    k = r.integers(8)
    if k == 0:
        A *= 1e200
    if k == 1:
        A *= 1e-200
    if k == 2 and n > 1:
        A[:, 1] = A[:, 0]
    b = pick(r, r.normal(size=m), A @ np.abs(r.normal(size=n)), np.zeros(m))
    kw = dict(maxiter=int(pick(r, 1, 2, 10**9))) if r.integers(4) == 0 else {}
    return nnls(layout(r, A), layout(r, b), **kw), None


def linprog(r):
    from scipy.optimize import linprog
    n = max(1, dim(r, 20))
    me, mu = int(r.integers(0, 6)), int(r.integers(0, 6))
    d = lambda *s: pick(r, r.normal(size=s), r.integers(-2, 3, size=s).astype(float))
    kw = {}
    if me:
        kw.update(A_eq=d(me, n), b_eq=d(me))
    if mu:
        kw.update(A_ub=d(mu, n), b_ub=d(mu))
    lo, hi = bounds(r, n)
    if r.integers(2):
        kw["bounds"] = list(zip(lo, hi))
    o = dict(maxupdate=int(pick(r, 1, 2, 10)), mast=bool(r.integers(2)), pivot=pick(r, "mrc", "bland"), maxiter=200)
    return linprog(d(n), method="revised simplex", options=o, **kw), None


def least_squares(r):
    from scipy.optimize import least_squares
    from scipy.sparse import csr_array
    n = dim(r, 20)
    F = Fun(r, n, int(max(1, n + pick(r, -1, 0, 0, 1, 5, 20))))
    lo, hi = bounds(r, n)
    kw = dict(method=pick(r, "trf", "trf", "dogbox", "lm"), loss=pick(r, "linear", "cauchy"))
    if r.integers(2):
        kw["bounds"] = (lo, hi)
    if r.integers(2):
        kw["jac"] = F.jac
    elif r.integers(2):
        kw["jac_sparsity"] = csr_array((r.integers(3, size=(F.m, n)) > 0).astype(int))
    return least_squares(F.res, start(r, n), max_nfev=50, **kw), F


def lsq_linear(r):
    from scipy.optimize import lsq_linear
    m, n = max(1, dim(r, 30)), max(1, dim(r, 30))
    return lsq_linear(layout(r, r.normal(size=(m, n))), r.normal(size=m), bounds=bounds(r, n), method=pick(r, "trf", "bvls")), None


def numdiff(r):
    from scipy.optimize._numdiff import approx_derivative, group_columns
    from scipy.sparse import csc_array, csr_array
    m, n = dim(r, 30), dim(r, 30)
    S = (r.integers(4, size=(m, n)) == 0).astype(pick(r, int, float, "i4"))
    S = pick(r, S, csr_array(S), csc_array(S))
    order = pick(r, 0, None, r.permutation(n))
    g = group_columns(S, order)
    A = r.normal(size=(m, n))
    approx_derivative(lambda x: A @ x, r.normal(size=n), sparsity=S, method=pick(r, "2-point", "3-point", "cs"))
    return g, None


def biteopt(r):
    from scipy.optimize import biteopt
    n = dim(r, 30)
    F = Fun(r, n)
    lo, hi = bounds(r, n, finite=True)
    F.solver = lambda: biteopt(F.f, list(zip(lo, hi)), maxfun=10)
    return biteopt(F.f, list(zip(lo, hi)), maxfun=int(pick(r, 1, 10, 300)), depth=int(pick(r, 1, 1, 2, 5)), callback=F.callback if r.integers(3) == 0 else None, rng=1), F


def cobyla(r):
    return run_minimize(r, "COBYLA", dict(maxiter=100), slsqp_cons, n=dim(r, 12))


def cobyqa(r):
    return run_minimize(r, "COBYQA", dict(maxfev=40), slsqp_cons, n=dim(r, 5))


SOLVERS = [lbfgsb, slsqp, tnc, trust_krylov, leastsq, fsolve, zeros, lsap, direct, isotonic, nnls, linprog, least_squares, lsq_linear, numdiff, biteopt, cobyla, cobyqa]
BY_NAME = {f.__name__: f for f in SOLVERS}


def touch(o, seen=None):
    """Read every number of a result, also after the solver is gone."""
    if isinstance(o, np.ndarray):
        return repr(o.sum()) + str(len(o.tobytes())) if o.dtype.kind in "fiu" else ""
    if isinstance(o, dict):
        return " ".join(f"{k}={touch(v)}" for k, v in o.items() if k not in ("hess_inv", "message"))
    if isinstance(o, (tuple, list)):
        return " ".join(touch(v) for v in o)
    return repr(o) if isinstance(o, (int, float, str)) else ""


def case(name, seed, out):
    print(f"CASE {name} {seed}", file=sys.stderr, flush=True)
    r = np.random.default_rng([sum(map(ord, name)), seed])
    signal.alarm(120)
    try:
        res, F = BY_NAME[name](r)
        text = touch(res)
        if F is not None and F.kept:
            text += f" kept {len(F.kept)} " + touch(F.kept)
    except SystemError as e:
        text = f"SYSTEMERROR {e}"
        print(f"ERROR: SYSTEMERROR: {name} {e} / {e.__cause__!r}"[:300], file=sys.stderr, flush=True)
    except Exception as e:
        text = f"{type(e).__name__} {e}"[:160].replace("\n", " ")
    signal.alarm(0)
    print(name, seed, text, file=out, flush=True)


def child(name, first, count, outname):
    faulthandler.enable()
    warnings.simplefilter("ignore")
    np.seterr(all="ignore")
    with open(outname, "a") as out:
        for s in range(first, first + count):
            case(name, s, out)


def parent(names, first, count):
    for name in names:
        s = first
        while s < first + count:
            block = min(100, first + count - s)
            out = f"out-{name}-{first}.txt"
            with open(f"err-{name}-{first}.log", "ab") as err:
                p = subprocess.run([sys.executable, __file__, "child", name, str(s), str(block), out], stderr=err)
                if p.returncode == 0:
                    s += block
                    continue
                last = [l for l in open(f"err-{name}-{first}.log", errors="replace") if l.startswith("CASE ")][-1].split()
                err.write(f"ERROR: DIED: code {p.returncode} in {name} {last[2]}\n".encode())
                s = int(last[2]) + 1
        print("done", name, flush=True)


def summary(files):
    seen = collections.OrderedDict()
    for fn in files:
        current, pending = "?", None
        for line in open(fn, errors="replace"):
            if line.startswith("CASE "):
                current = line[5:].strip()
            m = re.search(r"(\S*scipy/\S+?:\d+)(:\d+)?: runtime error: (.*)", line)
            if m:
                key = ("UBSAN", m[1].split("scipy/")[-1], re.sub(r"-?[\d.]+(e[+-]?\d+)?|0x\w+", "#", m[3])[:90])
                seen.setdefault(key, []).append(current)
            elif "ERROR: " in line:
                pending = line.split("ERROR: ")[1].strip()
                pending = re.sub(r"0x\w+|\d+", "#", pending).split(" on address")[0][:110]
                if pending.startswith(("DIED", "SYSTEMERROR", "LeakSan")):
                    seen.setdefault((pending, "", ""), []).append(current)
                    pending = None
            elif pending and re.match(r"\s+#\d+ ", line):
                f = re.search(r"in (\S+).* (\S*scipy/optimize/\S+)", line)
                if f and "blas_check" not in line:
                    seen.setdefault((pending, f[1], f[2].split("optimize/")[-1]), []).append(current)
                    pending = None
            elif pending and not line.strip():
                seen.setdefault((pending, "other", ""), []).append(current)
                pending = None
    for k, v in sorted(seen.items(), key=lambda kv: kv[1][0]):
        print(len(v), "x", *k, "| first", v[0], "| last", v[-1])


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "run":
        parent(list(BY_NAME) if sys.argv[2] == "all" else sys.argv[2].split(","), int(sys.argv[3]), int(sys.argv[4]))
    elif mode == "child":
        child(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5])
    elif mode == "one":
        warnings.simplefilter("ignore")
        case(sys.argv[2], int(sys.argv[3]), sys.stdout)
    else:
        summary(sys.argv[2:] or sorted(glob.glob("err-*.log")))
