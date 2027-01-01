"""Check every problem, and find its lowest minimum: verify.py OUT.json [--procs N] [SET ...]

Checks: sum of squares of the residuals = value, derivatives = numerical derivatives, value at
the start = published value. The best minimum comes from several solvers that start at x0 and at
five random points around it, and is compared with the published one.
"""

import json
import sys
import time
import warnings
from functools import cache
from multiprocessing import get_context

import numpy as np
from scipy.optimize import least_squares, minimize
from testsets import LOADERS, SETS


def slope(f, x):
    """Central differences, for three step sizes."""
    scale = np.maximum(np.abs(x), 1e-3)
    for h in (1e-4, 1e-5, 1e-6):
        yield np.array([(np.asarray(f(x + d)) - np.asarray(f(x - d))) / (2 * d.sum()) for d in np.diag(h * scale)]).T


def mismatch(f, df, x):
    """Largest relative difference of the derivatives df and numerical ones."""
    exact = np.asarray(df(x))
    size = np.max(np.abs(exact), axis=None) + 1e-30
    with np.errstate(all="ignore"):
        return float(np.nanmin([np.max(np.abs(exact - s)) / size if np.isfinite(s).all() else np.nan for s in slope(f, x)] + [np.inf]))


def points(p):
    """The start, and a point near it in case the start is special."""
    rng = np.random.default_rng(1)
    q = p.x0 + 0.01 * np.maximum(np.abs(p.x0), 0.1) * rng.uniform(-1, 1, p.dim)
    return [q if p.lo is None else np.clip(q, p.lo, p.hi), p.x0]


def solve(p, x):
    """Minima from several solvers that start at x."""
    limits = None if p.lo is None else list(zip(p.lo, p.hi))
    if p.r:
        bounds = (-np.inf, np.inf) if p.lo is None else (p.lo, p.hi)
        for method in ("trf", "dogbox"):
            for scale in ("jac", 1.0):
                yield lambda: least_squares(p.r, x, p.j or "2-point", bounds, method, x_scale=scale, ftol=1e-15, xtol=1e-15, gtol=1e-15, max_nfev=1000).x
    yield lambda: minimize(p.f, x, jac=p.g, method="L-BFGS-B", bounds=limits, options={"ftol": 0, "gtol": 1e-10, "maxiter": 5000, "maxfun": 20000}).x
    if p.g and limits is None:
        yield lambda: minimize(p.f, x, jac=p.g, method="BFGS", options={"gtol": 1e-10, "maxiter": 2000}).x
    if p.h and limits is None:
        yield lambda: minimize(p.f, x, jac=p.g, hess=p.h, method="trust-exact", options={"gtol": 1e-10, "maxiter": 1000}).x
    if p.dim < 8:
        yield lambda: minimize(p.f, x, method="Nelder-Mead", bounds=limits, options={"xatol": 1e-9, "fatol": 1e-12, "maxfev": 3000}).x


@cache
def load(name):
    return list(LOADERS[name]())


def check(job):
    name, index = job
    p = load(name)[index]
    warnings.simplefilter("ignore")
    np.seterr(all="ignore")
    notes, out = [], {"dim": p.dim, "limits": p.lo is not None, "points": p.points}
    f0 = p.f(p.x0)
    if not np.isfinite(f0):
        notes.append("start not finite")
    for x in points(p):
        if p.r and np.isfinite(p.f(x)) and abs(np.sum(p.r(x) ** 2) - p.f(x)) > 1e-9 * abs(p.f(x)) + 1e-12:
            notes.append("residuals do not give the value")
    checks = {"gradient": (p.f, p.g), "jacobian": (p.r, p.j), "hessian": (p.g, p.h)}
    for what, (f, df) in checks.items():
        if f and df:
            out[what] = min(mismatch(f, df, x) for x in points(p))
            if not out[what] < 1e-4 and what != "hessian":  # the loader leaves out a wrong one
                notes.append(f"{what} differs by {out[what]:.1g}")
    if p.fstart is not None and abs(f0 / p.fstart - 1) > 1e-5:
        notes.append(f"value at the start is {f0:.7g}, published {p.fstart:.7g}")
    found, t0 = [], time.time()
    rng = np.random.default_rng(2)
    starts = [p.x0]
    starts += [p.x0 + w * np.maximum(np.abs(p.x0), 0.1) * rng.uniform(-1, 1, p.dim) for w in (0.1, 0.5, 0.5, 1, 2)]
    for k, start in enumerate(starts):
        x = start if p.lo is None else np.clip(start, p.lo, p.hi)
        for run in solve(p, x):
            if time.time() - t0 > 60:
                break
            try:
                y = run()
            except Exception:
                continue
            if np.isfinite(p.f(y)) and (p.lo is None or ((y >= p.lo) & (y <= p.hi)).all()):
                found.append((p.f(y), k, y))
    if not found:
        return name, p.name, {**out, "status": "no solver finished"}
    best = min(found, key=lambda s: s[0])
    for _ in range(5):  # continue from the best point, until there is no progress
        more = []
        for run in solve(p, best[2]):
            try:
                y = run()
            except Exception:
                continue
            if np.isfinite(p.f(y)) and (p.lo is None or ((y >= p.lo) & (y <= p.hi)).all()):
                more.append((p.f(y), best[1], y))
        better = min(more, key=lambda s: s[0], default=best)
        drop = best[0] - better[0]
        best = min(best, better, key=lambda s: s[0])
        if drop <= 1e-6 * abs(best[0]) + 1e-10 or time.time() - t0 > 180:
            break
    if drop > 1e-4 * abs(best[0]) + 1e-8:
        notes.append("minimum not certain, all solvers stop early")
    out["fbest"], out["xbest"] = best[0], list(best[2])
    out["f0"], out["fdoc"] = f0, p.fdoc
    out["from start"] = min(s[0] for s in found if s[1] == 0) if any(s[1] == 0 for s in found) else None
    near = 1e-4 * max(1, abs(best[0]))
    out["other minima"] = sorted({float(f"{s[0]:.5g}") for s in found if s[1] == 0 and s[0] > best[0] + near})[:5]
    closed = p.lo is not None and np.isfinite(p.lo).all() and np.isfinite(p.hi).all()
    if not closed and (best[0] < -1e12 or np.max(np.abs(best[2])) > 1e12):
        notes.append("no finite minimum")
    if p.fdoc is not None:
        d = best[0] - p.fdoc
        tol = 1e-4 * max(1, abs(p.fdoc))
        out["published"] = "same" if abs(d) <= tol else "lower found" if d < 0 else "not reached"
    out["seconds"] = time.time() - t0
    out["status"] = "; ".join(dict.fromkeys(notes)) or "ok"
    return name, p.name, out


if __name__ == "__main__":
    args = sys.argv[2:]
    procs = int(args.pop(args.index("--procs") + 1)) if "--procs" in args else 4
    sets = [a for a in args if not a.startswith("-")] or SETS
    jobs = [(s, i) for s in sets for i in range(len(load(s)))]
    print(len(jobs), "problems")
    try:
        refs = json.load(open(sys.argv[1]))
    except FileNotFoundError:
        refs = {}
    with get_context("spawn").Pool(procs) as pool:
        for s, name, out in pool.imap_unordered(check, jobs):
            refs[f"{s}/{name}"] = out
            out["seconds"] = round(out.get("seconds", 0))
            print(f"{s}/{name}", out["status"], out.get("published", ""), flush=True)
    json.dump(dict(sorted(refs.items())), open(sys.argv[1], "w"), indent=0)
