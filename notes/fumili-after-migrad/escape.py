"""escape.py PART OUT [--procs N] [--every K]: MIGRAD; if it is valid and not accurate, look at the second derivatives.

A prototype in Python of a step that MIGRAD could take itself. Method "M+E": after a MIGRAD that is valid with a
covariance that is not accurate (or, for "M+E!", also if it is not valid), the matrix of second derivatives is measured
with differences. If it has a negative direction, the function is searched along it, both ways, and MIGRAD starts again
from the lowest point. The new result is kept if it is lower. All calls are counted. The record has the flags of
MIGRAD and the lowest eigenvalue, also where nothing is done.
"""

import argparse
import json
import sys
import warnings
from multiprocessing import get_context
from pathlib import Path

import gn
import numpy as np

METHODS = ["M+E", "M+E!"]
plain_method = gn.minuit_method


def flags(m):
    f = m.fmin
    return {"made_posdef": bool(f.has_made_posdef_covar), "hesse_failed": bool(f.hesse_failed), "posdef": bool(f.has_posdef_covar),
            "has_cov": bool(f.has_covariance), "accurate": bool(f.has_accurate_covar)}  # fmt: skip


def hessian(f, x, h, lo, hi):
    """Scaled second derivatives S[i, j] = H[i, j] h[i] h[j] from central differences. None if a point is not finite."""
    n = len(x)
    if lo is not None:  # keep all points inside the limits
        room = np.minimum(x - lo, hi - x) / 2.1
        h = np.minimum(h, np.where(np.isfinite(room), room, h))
        if np.any(h <= 0):
            return None, h
    h = h.copy()
    f0 = f(x)
    s = np.empty((n, n))
    plus, minus = np.empty(n), np.empty(n)
    for i in range(n):
        for _ in range(9):  # errors of such a fit can be far too large: shorten the step until the change is about 1
            e = np.zeros(n)
            e[i] = h[i]
            plus[i], minus[i] = f(x + e), f(x - e)
            s[i, i] = plus[i] + minus[i] - 2 * f0
            if abs(s[i, i]) <= 1:
                break
            h[i] /= 10
    for i in range(n):
        for j in range(i):
            e = np.zeros(n)
            e[i], e[j] = h[i], h[j]
            s[i, j] = s[j, i] = (f(x + e) - plus[i] - plus[j] + f0 + f(x - e) - minus[i] - minus[j] + f0) / 2
    return (s if np.all(np.isfinite(s)) else None), h


def search(f, x, d, lo, hi, f0):
    """Lowest point along x + t d for t = +-1, +-2, +-4, ... while the function goes down."""
    best, fbest = x, f0
    for sign in (1.0, -1.0):
        t, last = sign, f0
        for _ in range(12):
            p = x + t * d
            if lo is not None:
                p = np.clip(p, lo, hi)
            v = f(p)
            if not np.isfinite(v) or v >= last:
                break
            if v < fbest:
                best, fbest = p, v
            last, t = v, 2 * t
    return best, fbest


def minuit_method(name, case, meter):
    if name not in METHODS:
        return plain_method(name, case, meter)
    m = gn.new_minuit(case, meter, case.x0)
    try:
        m.migrad(ncall=meter.budget)
    except gn.Budget as e:
        return m, False, [{"alg": "M", "limit": True, "valid": False, "calls": meter.n}], f"budget: {e}"
    stages = [gn.stage(m) | flags(m) | {"calls": meter.n}]
    if (m.valid and not m.accurate) or (name.endswith("!") and not m.valid):
        before = meter.n
        x = np.array(m.values)
        err = np.array(m.errors)
        h = np.where(np.isfinite(err) & (err > 0), 0.3 * err, 1e-3 * (1 + np.abs(x)))
        cost = case.cost(meter)
        f = lambda p: float(cost(*p))  # noqa: E731
        lo, hi = (np.array(case.lo, float), np.array(case.hi, float)) if case.lim else (None, None)
        info = {"alg": "E", "valid": bool(m.valid), "kept": False}
        try:
            s, h = hessian(f, x, h, lo, hi)
            if s is not None:
                w, v = np.linalg.eigh(s)
                info |= {"lowest": float(w[0]), "highest": float(w[-1]), "negative": int((w < -1e-3).sum())}
                if w[0] < -1e-3:
                    p, fp = search(f, x, v[:, 0] * h, lo, hi, float(m.fval))
                    info["drop_search"] = float(m.fval - fp)
                    if fp < m.fval:
                        second = gn.new_minuit(case, meter, p)
                        if np.all(np.isfinite(err)) and np.all(err > 0):
                            second.errors = err
                        second.migrad(ncall=meter.budget)
                        info |= gn.stage(second) | flags(second) | {"kept": bool(second.fval < m.fval)}
                        if info["kept"]:
                            m = second
        except gn.Budget:
            info["limit"] = True
        stages.append(info | {"calls": meter.n - before})
    return m, bool(m.valid), stages, ""


gn.minuit_method = minuit_method


def work(job):
    warnings.simplefilter("ignore")
    np.seterr(all="ignore")
    part, args, done = job
    case = (gn.corpus_case if part == "corpus" else gn.collection_case)(*args)
    if case.info["side"]:
        return ""
    start = float(case.value(case.x0))
    return "".join(json.dumps(case.info | {"f0": start} | gn.solve(s, case)) + "\n" for s in METHODS if (case.info["key"], s) not in done)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("part", choices=("corpus", "collections"))
    a.add_argument("out")
    a.add_argument("--procs", type=int, default=1)
    a.add_argument("--every", type=int, default=1)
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
    todo = [(a.part, j, done) for j in gn.jobs(a.part)[:: a.every]]
    with open(path, "a") as out, get_context("spawn").Pool(a.procs, maxtasksperchild=200) as pool:
        for text in pool.imap_unordered(work, todo, chunksize=1):
            out.write(text)
            out.flush()
