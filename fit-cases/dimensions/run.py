"""Fit every case with every method, compare to reference.json, write JSON lines.

A method that starts with `then-` continues from the default fit and its cost
includes that fit. The reference is used for scoring only.
"""

import argparse
import json
import platform
import warnings
from concurrent.futures import ProcessPoolExecutor
from fnmatch import fnmatch

import numpy as np
from iminuit import Minuit
from scipy.optimize import OptimizeWarning

from cases import suite
from reference import CONTOUR, Profile, load
from workflow import checked

SINGLE = {
    "default": {},
    "once": {"once": True},
    "strategy-0": {"strategy": 0},
    "strategy-2": {"strategy": 2},
    "tolerance": {"tol": 1e-3},
    "gradient": {"grad": True},
    "gradient-0": {"grad": True, "strategy": 0},
    "simplex-first": {"simplex": True},
    "scipy": {"scipy": True},
    "scipy-gradient": {"scipy": True, "grad": True},
    "curvature-steps": {"steps": True},
    "precision": {"precision": True},
}
# Only for cases with a `domain`: limits that keep the objective finite, or +inf outside.
DOMAIN = {"domain-limits": {"domain": True}, "return-inf": {"inf": True}}
WORKFLOW = "checked"  # the sequence in workflow.py, chosen after seeing the others
FOLLOW = (
    "then-again",
    "then-hesse",
    "then-hesse-migrad",
    "then-strategy-2",
    "then-simplex",
    "then-tolerance",
    "then-steps",
    "then-rescale",
    "then-precision",
    "then-scipy",
    "then-starts",
)


class Exhausted(Exception):
    pass


class Counted:
    """Count and cap the calls made by the minimizer."""

    def __init__(self, case, cap):
        self.case, self.cap = case, cap
        self.nfcn = self.ngrad = self.bad = self.badx = 0

    def f(self, x):
        if self.nfcn + self.ngrad >= self.cap:
            raise Exhausted
        self.nfcn += 1
        self.badx += not np.all(np.isfinite(x))
        v = float(self.case.f(np.asarray(x)))
        self.bad += not np.isfinite(v)
        return v

    def g(self, x):
        if self.nfcn + self.ngrad >= self.cap:
            raise Exhausted
        self.ngrad += 1
        return self.case.grad(np.asarray(x))


def noise(count, x, step):
    """Relative noise of the value from fourth differences over a tiny interval.

    Minuit2 multiplies its precision by the value plus the error definition.
    """
    d = np.zeros(len(x))
    d[0] = 1e-7 * max(abs(x[0]), step[0])
    v = np.array([count.f(x + k * d) for k in range(9)])
    if not np.all(np.isfinite(v)):
        return None
    level = np.sqrt(np.mean(np.diff(v, 4) ** 2) / 70)
    return level / (abs(v[0]) + count.case.up)


def curvature_steps(count, case, x):
    """Per coordinate, the distance at which the value rises by about one error."""
    out, f0 = [], count.f(x)
    for i in range(case.n):
        h = 0.01 * abs(x[i]) or 0.1
        lo, hi = case.limits[i]
        for _ in range(12):
            ends = []
            for s in (-h, h):
                y = x.copy()
                y[i] += s
                ok = (lo is None or y[i] >= lo) and (hi is None or y[i] <= hi)
                ends.append(count.f(y) if ok else np.nan)
            c = (ends[0] + ends[1] - 2 * f0) / 2
            if np.isfinite(c) and 0.01 * case.up < c < 100 * case.up:
                h *= np.sqrt(case.up / c)
                break
            if np.isfinite(c) and c > 0:
                h *= np.clip(np.sqrt(case.up / c), 1e-4, 1e4)
            else:
                h *= 0.1 if not np.isfinite(c) else 10
        out.append(h)
    return np.array(out)


def build(case, count, start, *, grad=False, strategy=1, tol=0.1, step=None):
    m = Minuit(count.f, np.array(start), grad=count.g if grad else None)
    m.errordef = case.up
    m.limits = case.limits
    m.strategy = strategy
    m.tol = tol
    if step is not None:
        m.errors = step
    return m


def single(case, count, opt):
    step = None
    x = np.array(case.start)
    if opt.get("steps"):
        step = curvature_steps(count, case, x)
    m = build(
        case,
        count,
        x,
        grad=opt.get("grad", False),
        strategy=opt.get("strategy", 1),
        tol=opt.get("tol", 0.1),
        step=step,
    )
    if opt.get("precision"):
        eps = noise(count, x, list(m.errors))
        if eps and eps > 4e-16:
            m.precision = eps
    if opt.get("simplex"):
        m.simplex()
    if opt.get("scipy"):
        m.scipy()
    elif opt.get("once"):
        m.migrad(iterate=1, use_simplex=False)
    else:
        m.migrad()
    return m


def rescaled(case, count, m):
    """Fit again in the eigenvectors of the first covariance. Free problems only."""
    if any(v is not None for pair in case.limits for v in pair) or m.covariance is None:
        return None
    w, v = np.linalg.eigh(np.asarray(m.covariance))
    if not (np.all(np.isfinite(w)) and w.min() > 0):
        return None
    x0, a = np.array(m.values), v * np.sqrt(w)
    z = Minuit(lambda z: count.f(x0 + a @ z), np.zeros(case.n))
    z.errordef, z.errors = case.up, [1.0] * case.n
    z.migrad()
    cov = None if z.covariance is None else a @ np.asarray(z.covariance) @ a.T
    return pack(z, x0 + a @ np.array(z.values), cov)


def follow(case, count, name):
    m = single(case, count, {})
    first = pack(m)
    x = np.array(m.values)
    if name == "then-again":
        m.migrad()
    elif name == "then-hesse":
        m.hesse()
    elif name == "then-hesse-migrad":
        m.hesse()
        m.migrad()
    elif name == "then-strategy-2":
        m.strategy = 2
        m.migrad()
    elif name == "then-simplex":
        m.simplex()
        m.migrad()
    elif name == "then-tolerance":
        m.tol = 1e-3
        m.migrad()
    elif name == "then-steps":
        m = build(case, count, x, step=curvature_steps(count, case, x))
        m.migrad()
    elif name == "then-rescale":
        return first, rescaled(case, count, m) or first
    elif name == "then-precision":
        eps = noise(count, x, list(m.errors))
        if eps and eps > 4e-16:
            m = build(case, count, x)
            m.precision = eps
            m.migrad()
    elif name == "then-scipy":
        m.scipy()
    elif name == "then-starts":
        r = np.random.default_rng(5)
        best = first
        for _ in range(4):
            s = np.array(case.start)
            s = s + r.normal(0, 1, case.n) * np.maximum(2 * np.abs(s), 1)
            for i, (lo, hi) in enumerate(case.limits):
                s[i] = np.clip(
                    s[i], -np.inf if lo is None else lo, np.inf if hi is None else hi
                )
            other = build(case, count, s)
            if not np.isfinite(count.f(s)):
                continue
            other.migrad()
            best = better(best, pack(other))
        return first, best
    return first, pack(m)


def pack(m, x=None, cov=None):
    fmin = m.fmin
    cov = m.covariance if cov is None else cov
    return {
        "x": np.array(m.values if x is None else x),
        "fval": m.fval,
        "valid": bool(m.valid),
        "accurate": bool(m.accurate),
        "edm": float(fmin.edm),
        "limit": bool(fmin.has_parameters_at_limit),
        "cov": None if cov is None else np.asarray(cov),
        "m": m,
    }


def better(old, new):
    """The rule a user can apply: valid first, then the lower value."""
    if new["valid"] != old["valid"]:
        return new if new["valid"] else old
    return new if new["fval"] < old["fval"] else old


def score(case, ref, fit):
    """Compare a returned point and its errors with the reference."""
    out = {k: fit[k] for k in ("valid", "accurate", "edm", "limit")}
    x = fit["x"]
    with np.errstate(all="ignore"):
        value = float(case.exact(x))
    if case.kind == "none":
        return out | {"excess": value / case.up, "correct": False, "pull": None}
    excess = (value - ref["fval"]) / case.up
    pull = float(np.max(np.abs(x - ref["x"]) / ref["scale"]))
    out |= {"excess": excess, "correct": bool(excess <= 0.01), "pull": pull}
    if case.kind == "regular" and fit["cov"] is not None:
        with np.errstate(all="ignore"):
            e = np.sqrt(np.diag(fit["cov"]))[ref["free"]] / ref["sigma"]
        e = np.nan_to_num(e, nan=0.0)
        out |= {"err_min": float(e.min()), "err_max": float(e.max())}
    return out


def rise_check(case, m, count):
    """Move one reported error along each of up to ten profile directions.

    For a parabola with the reported covariance C, a step C[:, i] / error[i] raises
    the value by one error definition on both sides. A direction that leaves the
    limits is skipped.
    """
    if m.covariance is None:
        return None
    before = count.nfcn
    x, c = np.array(m.values), np.asarray(m.covariance)
    out = []
    for i in range(min(case.n, 10)):
        if not c[i, i] > 0:
            continue
        pair = [x + sign * c[:, i] / np.sqrt(c[i, i]) for sign in (-1, 1)]
        if all(
            (lo is None or v >= lo) and (hi is None or v <= hi)
            for y in pair
            for v, (lo, hi) in zip(y, case.limits)
        ):
            out += [(count.f(y) - m.fval) / case.up for y in pair]
    out = [v if np.isfinite(v) else 1e9 for v in out]
    return [min(out), max(out), count.nfcn - before] if out else None


def intervals(case, ref, m, count):
    """MINOS endpoints in units of the reference half-width, with their status."""
    out, before = [], count.nfcn + count.ngrad
    m.strategy = 1
    for i in case.interest:
        try:
            m.minos(i)
        except (RuntimeError, ValueError) as e:
            out.append({"i": i, "raised": str(e)[:80]})
            continue
        r = m.merrors[i]
        if case.kind == "none":
            out.append({"i": i, "valid": [bool(r.lower_valid), bool(r.upper_valid)]})
            continue
        lo, hi = ref["minos"][str(i)]
        half = (hi[0] - lo[0]) / 2
        out.append(
            {
                "i": i,
                "lower": float((m.values[i] + r.lower - lo[0]) / half),
                "upper": float((m.values[i] + r.upper - hi[0]) / half),
                "valid": [bool(r.lower_valid), bool(r.upper_valid)],
                "new": bool(r.lower_new_min or r.upper_new_min),
                "at_limit": [bool(r.at_lower_limit), bool(r.at_upper_limit)],
                "true_limit": [bool(lo[1]), bool(hi[1])],
            }
        )
    return out, count.nfcn + count.ngrad - before


def contour(case, ref, m, count):
    before = count.nfcn + count.ngrad
    try:
        pts = m.mncontour(0, 1, size=12)[:-1]
    except (RuntimeError, ValueError) as e:
        return {"raised": str(e)[:80], "calls": count.nfcn + count.ngrad - before}
    calls = count.nfcn + count.ngrad - before
    if pts.ndim != 2 or len(pts) < 3:
        return {"points": 0, "calls": calls}
    p = Profile(case, ref)
    rise = [p({0: float(a), 1: float(b)}) / CONTOUR for a, b in pts]
    miss = 0.0
    for i in (0, 1):
        lo, hi = (e[0] for e in ref["extent"][str(i)])
        c = pts[:, i]
        miss = max(miss, abs(c.min() - lo) / (hi - lo), abs(c.max() - hi) / (hi - lo))
    return {
        "points": len(np.unique(pts, axis=0)),
        "rise": [float(min(rise)), float(max(rise))],
        "extent": float(miss),
        "calls": calls,
    }


def work(job):
    name, method, cap = job
    warnings.simplefilter("ignore")
    warnings.simplefilter("ignore", OptimizeWarning)
    np.seterr(all="ignore")
    case = next(c for c in suite() if c.name == name)
    ref = load()[name]
    count = Counted(case, cap)
    row = {"case": name, "family": case.family, "n": case.n, "method": method}
    row |= {"kind": case.kind, "system": platform.machine()}
    try:
        if method in SINGLE or method in DOMAIN:
            opt = SINGLE.get(method) or DOMAIN.get(method, {})
            if opt.get("domain"):
                case.limits = case.domain
            if opt.get("inf"):
                raw = case.f
                case.f = lambda x: v if np.isfinite(v := raw(x)) else np.inf
            m = single(case, count, opt)
            fit = pack(m)
            row |= score(case, ref, fit)
        elif method == WORKFLOW:
            m, back, a = checked(count.f, case.start, case.up, case.limits)
            cov = None if a is None else a @ np.asarray(m.covariance) @ a.T
            row |= score(case, ref, pack(m, back(np.array(m.values)), cov))
        else:
            first, last = follow(case, count, method)
            row |= score(case, ref, last)
            row["kept"] = score(case, ref, better(first, last))
    except Exhausted:
        row |= {"valid": False, "accurate": False, "correct": False, "capped": True}
    except (RuntimeError, ValueError, np.linalg.LinAlgError) as e:
        row |= {"valid": False, "accurate": False, "correct": False}
        row["raised"] = f"{type(e).__name__}: {e}"[:120]
    row |= {"nfcn": count.nfcn, "ngrad": count.ngrad, "nonfinite": count.bad}
    row["nonfinite_input"] = count.badx
    if method in SINGLE and row["valid"]:
        count.cap += cap
        row["check"] = rise_check(case, m, count)
    if method in ("default", "gradient", "strategy-2") and row["valid"]:
        try:
            row["minos"], row["minos_calls"] = intervals(case, ref, m, count)
            if row["correct"] and "extent" in ref:
                row["contour"] = contour(case, ref, m, count)
        except Exhausted:
            row["profile_capped"] = True
    return row


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", required=True)
    p.add_argument("--cases", default="*")
    p.add_argument("--methods", nargs="*", default=[*SINGLE, WORKFLOW, *FOLLOW])
    p.add_argument("--cap", type=int, default=100_000)
    p.add_argument("--jobs", type=int, default=6)
    a = p.parse_args()
    names = [c.name for c in suite() if fnmatch(c.name, a.cases)]
    jobs = [(n, m, a.cap) for n in names for m in a.methods]
    if len(a.methods) > 1:
        extra = [c.name for c in suite() if c.domain and c.name in names]
        jobs += [(n, m, a.cap) for n in extra for m in DOMAIN]
    with ProcessPoolExecutor(a.jobs) as pool, open(a.output, "w") as out:
        for row in pool.map(work, jobs, chunksize=4):
            out.write(json.dumps(row) + "\n")
            out.flush()


if __name__ == "__main__":
    main()
