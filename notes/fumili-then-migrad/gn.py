"""gn.py PART OUT [--procs N] [--every K] [--methods A,B]: Gauss-Newton, then MIGRAD. One JSON line per fit and method.

PART: corpus or collections. Uses the problems, starts and limits of bench.py. All calls of the model are counted here.
"""

import argparse
import json
import os
import platform
import sys
import time
import warnings
import zlib
from multiprocessing import get_context
from pathlib import Path

import bench
import numpy as np
import run as old
from iminuit import Minuit, cost
from scipy.optimize import least_squares
from solvers import finite, inverse, polish

METHODS = "M,F1,F0,F0>M,F1?M,M>M,trf,F1>M,F0?M,F0>Mcold,f0>M,f1?M".split(",")
# M: migrad at strategy 1. F0, F1: fumili at strategy 0 or 1. a>b: a, then b. a?b: b only if a is not valid.
# f0, f1: fumili with its own default call limit, so that a run that does not converge leaves calls for migrad.
# cold: new Minuit object that gets only the parameter values
SHIFTS = 5


class Budget(Exception):
    pass


METER = []  # the meter of the running template fit
template_pred = cost.Template._pred
cost.Template._pred = lambda self, a: METER[-1](template_pred, self, a) if METER else template_pred(self, a)


class Meter:
    """Counts the calls of a model and stops the fit at the limits."""

    def __init__(self, model, budget, seconds):
        self.model, self.budget, self.seconds = model, budget, seconds
        self.n, self.t = 0, 0.0
        self.stop = time.perf_counter() + seconds

    def __call__(self, *args):
        t = time.thread_time()
        v = self.model(*args)
        self.t += time.thread_time() - t
        self.n += 1
        if self.n > self.budget:
            raise Budget("calls")
        if time.perf_counter() > self.stop:
            raise Budget("seconds")
        return v


class Case:
    """One fit: cost(model) -> cost function of iminuit, residuals(model) or None."""

    def __init__(self, info, model, cost, residuals, x0, lo, hi, value, ref, seconds):
        self.info, self.model, self.cost, self.residuals = info, model, cost, residuals
        self.x0, self.lo, self.hi, self.value, self.ref, self.seconds = np.array(x0, float), lo, hi, value, ref, seconds
        self.lim = finite(lo, hi)


def shifted(x0, lo, hi, shift, name):
    if not shift:
        return x0
    rng = np.random.default_rng([shift, len(x0), zlib.crc32(name.encode())])
    x = x0 + 0.1 * np.where(x0 != 0, np.abs(x0), 0.1) * rng.uniform(-1, 1, len(x0))
    return np.clip(x, lo, hi) if finite(lo, hi) else x


def corpus_case(i, shift):
    p, limits, k, label, x0 = bench.corpus_fits()[i]
    lo, hi = old.bounds(p, limits)
    ref = bench.corpus_refs()[f"{p.name}/{'limits' if limits else 'free'}"]
    x0 = np.array(x0, float)
    if shift:
        margin = np.where(np.isfinite(hi - lo), 1e-3 * (hi - lo), 1e-3 * (1 + np.abs(x0)))
        x0 = np.clip(shifted(x0, None, None, shift, f"{p.name}/{k}"), lo + margin, hi - margin)
    names = [f"p{j}" for j in range(len(x0))]
    if p.make is None:
        make = lambda m: cost.LeastSquares(p.x, p.y, p.ye, m, name=names)  # noqa: E731
    elif p.model is None:  # a template has no model, so count its predictions

        def make(m):
            METER[:] = [m] if isinstance(m, Meter) else []
            return p.make(None)
    else:
        make = p.make
    model = (lambda x, *q: p.model(x, *map(np.float64, q))) if p.model else (lambda f, c, a: f(c, a))
    residuals = (lambda m: old.residuals(p, m)) if p.model and p.kind != "unbinned likelihood" else None
    info = {"key": f"{p.name}/{'limits' if limits else 'free'}/{k}/{shift}", "suite": "corpus", "problem": p.name, "source": p.family,
            "kind": p.kind, "limits": limits, "start": label, "i": k, "shift": shift, "n": len(x0), "tags": list(p.tags), "side": residuals is None}  # fmt: skip
    return Case(info, model, make, residuals, x0, lo, hi, old.objective(p), ref["fval"], 20)


def collection_case(i, seed, shift):
    p = lsq_problems()[i]
    n = len(p.x0)
    x0 = np.array(p.x0, float)
    if seed:  # as in bench.py
        x0 = x0 + 0.2 * np.where(x0 != 0, np.abs(x0), 1) * np.random.default_rng([seed, n, 6]).uniform(-1, 1, n)
        if p.lo is not None:
            x0 = np.clip(x0, p.lo, p.hi)
    x0 = shifted(x0, p.lo, p.hi, shift, p.name)
    size = len(p.r(p.x0))
    dof = max(size - n, 1)
    w = 1 / max(p.fbest / dof, 1e-6 * p.f(p.x0) / dof, 1e-300)
    names = [f"p{j}" for j in range(n)]
    info = {"key": f"{p.name}/{seed}/{shift}", "suite": "collections", "problem": p.name, "source": p.source, "kind": "least squares",
            "limits": finite(p.lo, p.hi), "start": "far" if p.name.endswith("-far") else "moved" if seed else "published", "i": seed, "shift": shift, "n": n, "tags": [], "side": False}  # fmt: skip
    return Case(
        info, lambda _, *q: w**0.5 * p.r(np.array(q, float)), lambda m: cost.LeastSquares(np.arange(size) * 1.0, np.zeros(size), np.ones(size), m, name=names),
        lambda m: lambda q: m(None, *q), x0, p.lo, p.hi, lambda x: w * p.f(x), w * p.fbest, 10,
    )  # fmt: skip


_lsq = []


def lsq_problems():
    if not _lsq:
        _lsq.extend(p for p in bench.collection_problems() if p.r is not None and len(p.x0) <= 24)
    return _lsq


def new_minuit(case, meter, x, strategy=1):
    m = Minuit(case.cost(meter), *x)
    m.limits = list(zip(case.lo, case.hi)) if case.lim else None
    m.strategy = strategy
    return m


def stage(m):
    f = m.fmin
    return {"alg": f.algorithm, "fval": float(f.fval), "edm": float(f.edm), "valid": bool(m.valid), "calls": None, "limit": bool(f.has_reached_call_limit),
            "above_edm": bool(f.is_above_max_edm), "at_limit": bool(f.has_parameters_at_limit), "accurate": bool(m.accurate)}  # fmt: skip


def minuit_method(name, case, meter):
    """Return the Minuit object, valid, stages. Keeps the last finished stage if the limit ends the next one."""
    budget = meter.budget
    steps = name.replace("cold", "").replace(">", " > ").replace("?", " ? ").split()
    m, stages, message = new_minuit(case, meter, case.x0), [], ""
    valid, op = False, ">"
    for s in steps:
        if s in ">?":
            op = s
            continue
        if stages and op == "?" and valid:
            break
        if stages and name.endswith("cold"):
            m = new_minuit(case, meter, np.array(m.values))
        before = meter.n
        try:
            if s == "M":
                m.strategy = 1
                m.migrad(ncall=budget)
            else:
                m.strategy = int(s[1])
                m.fumili(ncall=budget if s[0] == "F" else None)
        except Budget as e:
            stages.append({"alg": s, "limit": True, "valid": False, "calls": meter.n - before})
            return m, False, stages, f"budget: {e}"
        stages.append(stage(m) | {"calls": meter.n - before})
        valid = bool(m.valid)
    return m, valid, stages, message


def solve(name, case):
    n = len(case.x0)
    meter = Meter(case.model, 2000 + 1000 * n, case.seconds)
    t = time.thread_time()
    m, stages, native, message, x, ok = None, [], None, "", case.x0, False
    try:
        if name == "trf":
            r = least_squares(
                case.residuals(meter), case.x0, method="trf", x_scale="jac", max_nfev=meter.budget,
                bounds=(case.lo, case.hi) if case.lim else (-np.inf, np.inf),
            )  # fmt: skip
            x, ok, message = r.x, bool(r.success), r.message
            cov = inverse(r.jac.T @ r.jac)
            native = None if cov is None else np.sqrt(np.diag(cov).clip(0))
        else:
            m, ok, stages, message = minuit_method(name, case, meter)
            x = np.array(m.values)
            native = np.array(m.errors) if m.covariance is not None else None
    except Budget as e:
        message = f"budget: {e}"
    except Exception as e:  # noqa: BLE001 - a method that raises has failed
        message = f"{type(e).__name__}: {e}"[:120]
    ms, calls = 1e3 * (time.thread_time() - t), meter.n
    x, metered = np.asarray(x, float), METER[:]
    METER.clear()
    v = float(case.value(x)) if np.all(np.isfinite(x)) else np.inf
    row = {"method": name, "valid": ok, "fval": v, "ref": float(case.ref), "calls": calls, "ms": ms, "model_ms": 1e3 * meter.t, "stages": stages, "message": str(message)[:120], "x": x.tolist()}
    # the last step is not part of the method: HESSE at the end point, for the comparison of errors
    if abs(v - case.ref) < 0.01:
        METER[:] = metered
        meter.n, meter.budget, meter.stop = 0, 50000, time.perf_counter() + case.seconds
        try:
            if m is None:
                m = new_minuit(case, meter, x)
                if native is not None and np.all(native > 0) and np.all(np.isfinite(native)):
                    m.errors = native
            m.strategy = 1
            m.hesse()
            if m.covariance is not None:
                row["hesse"], row["hesse_ok"] = list(m.errors), bool(m.accurate)
        except Exception as e:  # noqa: BLE001
            row["hesse_message"] = f"{type(e).__name__}: {e}"[:100]
        METER.clear()
        if native is not None:
            row["native"] = native.tolist()
    elif ok:
        fit = bench.corpus_type()(None, case.x0, lo=case.lo, hi=case.hi, value=case.value, ref=case.ref)
        inner = case.cost(case.model)
        fit.f = lambda q: float(inner(*q))
        try:
            row["drop"] = float(v - polish(fit, x, v))
        except Exception as e:  # noqa: BLE001
            row["drop_message"] = f"{type(e).__name__}: {e}"[:100]
    return row


def work(job):
    warnings.simplefilter("ignore")
    np.seterr(all="ignore")
    part, args, methods, done = job
    case = (corpus_case if part == "corpus" else collection_case)(*args)
    start = float(case.value(case.x0))
    return "".join(
        json.dumps(case.info | {"f0": start} | solve(s, case)) + "\n"
        for s in methods
        if (case.info["key"], s) not in done and not (s == "trf" and case.residuals is None)
    )


def jobs(part):
    if part == "corpus":
        return [(i, s) for s in range(SHIFTS + 1) for i in range(len(bench.corpus_fits()))]
    n = len(lsq_problems())
    return [(i, 0, s) for s in range(SHIFTS + 1) for i in range(n)] + [(i, 1, 0) for i in range(n)]


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("part", choices=("corpus", "collections"))
    a.add_argument("out")
    a.add_argument("--procs", type=int, default=1)
    a.add_argument("--every", type=int, default=1)
    a.add_argument("--methods", default=",".join(METHODS))
    a = a.parse_args()
    path, done = Path(a.out), set()
    if path.exists():
        good = []
        for line in path.read_text().splitlines():
            try:
                r = json.loads(line)
                done.add((r["key"], r["method"]))
                good.append(line)
            except ValueError:
                print("dropped a broken line", file=sys.stderr)
        path.write_text("".join(g + "\n" for g in good))
    import iminuit
    import scipy

    info = {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__, "iminuit": iminuit.__file__, "machine": platform.machine(), "args": vars(a), "load": os.getloadavg()}
    path.with_suffix(".info.json").write_text(json.dumps(info, indent=1))
    todo = [(a.part, j, a.methods.split(","), done) for j in jobs(a.part)[:: a.every]]
    with open(path, "a") as out, get_context("spawn").Pool(a.procs, maxtasksperchild=200) as pool:
        for text in pool.imap_unordered(work, todo, chunksize=1):
            out.write(text)
            out.flush()
