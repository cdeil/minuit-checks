"""bench.py PART OUT [--procs N] [--only WORD]: run one part of the benchmark, one JSON line per fit."""

import argparse
import json
import os
import platform
import sys
import warnings
from collections import defaultdict
from functools import cache
from multiprocessing import get_context
from pathlib import Path

import corpus
import iminuit
import lmfit
import numpy as np
import run as old
import scipy
import solvers
import typical
from families import FAMILIES, make, rescale
from scipy.optimize import lsq_linear, minimize
from solvers import DERIVATIVE_FREE, GRADIENT, HESSIAN, LSQ, MINUIT, can, finite, solve

SCALAR = [*MINUIT, *DERIVATIVE_FREE, *GRADIENT]
NUMERICAL = [*SCALAR, *LSQ]
ANALYTICAL = ["migrad0", "migrad1", "migrad2", *GRADIENT, *[f"{h}:h" for h in HESSIAN], *LSQ]
WRAPPED = [*DERIVATIVE_FREE, *GRADIENT]


def newton(fit, x, free):
    for _ in range(30):
        g, h = fit.g(x)[free], fit.h(x)[np.ix_(free, free)]
        d, t = np.linalg.solve(h, -g), 1.0
        while t > 1e-4:
            y = x.copy()
            y[free] += t * d
            if fit.lo is not None:
                y = np.clip(y, fit.lo, fit.hi)
            if fit.f(y) <= fit.f(x):
                break
            t /= 2
        else:
            return x
        x = y
    return x


def reference(fit, x):
    """Minimum near the true parameters, from strict fits with exact derivatives."""
    lim = finite(fit.lo, fit.hi)
    bounds = list(zip(fit.lo, fit.hi)) if lim else None
    x = np.clip(x, fit.lo, fit.hi) if lim else x
    with np.errstate(all="ignore"):
        for _ in range(3):
            x = minimize(fit.f, x, jac=fit.g, method="L-BFGS-B", bounds=bounds, options={"ftol": 0, "gtol": 1e-9, "maxiter": 20000, "maxfun": 20000}).x
        active = (x <= fit.lo) | (x >= fit.hi) if lim else np.zeros(len(x), bool)
        x = newton(fit, x, ~active)
    fit.ref, fit.xref = fit.f(x), x
    if not active.any():
        fit.err = np.sqrt(np.diag(2 * np.linalg.inv(fit.h(x))))
    return fit


@cache
def base_fit(family, n, seed):
    f = make(family, n, seed)
    return reference(f, f.truth)


def start(f, family, kind, seed):
    rng = np.random.default_rng([seed, len(f.truth), 3])
    u = rng.uniform(-1, 1, len(f.truth))
    if family == "valley":
        classic = np.where(np.arange(len(u)) % 2, 1.0, -1.2)
        return f.truth + 0.3 * u if kind == "near" else classic + 0.1 * u
    return f.xref + {"near": 3, "far": 20}[kind] * f.err * u


def family_fit(family, n, seed, kind):
    f = base_fit(family, n, seed)
    return type(f)(f.f, start(f, family, kind, seed), f.g, f.h, f.r, f.j, ref=f.ref, xref=f.xref, err=f.err, truth=f.truth)


def numerical(f):
    f.g = f.h = None
    return f


# --- parts: lists of jobs, each job gives rows


def job_corpus(i):
    p, limits, k, label, x0 = corpus_fits()[i]
    ref = corpus_refs()[f"{p.name}/{'limits' if limits else 'free'}"]
    r = old.residuals(p, p.model) if p.model else None
    lo, hi = old.bounds(p, limits)
    if p.make:
        c = p.make(old.Counted(p.model) if p.model else None)
        f = lambda x: float(c(*x))  # noqa: E731
    else:
        f = lambda x: float(np.sum(r(x) ** 2))  # noqa: E731
    fit = corpus_type()(f, x0, r=r, lo=lo, hi=hi, value=old.objective(p), ref=ref["fval"], xref=np.array(ref["x"]))
    if ref["errors"]:
        fit.err = np.array(ref["errors"])
    info = {"problem": p.name, "source": p.family, "kind": p.kind, "limits": limits, "start": label.replace("published ", ""), "i": k}
    for setting in os.environ.get("SETTINGS", "default,matched,tight,own").split(","):
        for s in NUMERICAL:
            if can(s, fit) and not (s == "lm" and len(r(x0)) < len(x0)):
                yield info | solve(s, fit, setting)
    for s in WRAPPED:
        for m in ("M0:", "M1:"):
            if can(m + s, fit):
                yield info | solve(m + s, fit)
                if m == "M1:":
                    yield info | solve(m + s, fit, "own")


def corpus_type():
    from families import Fit

    return Fit


@cache
def corpus_fits():
    return list(old.fits(None))


@cache
def corpus_refs():
    with open(corpus.HERE / "references.json") as f:
        return json.load(f)


@cache
def collection_problems():
    import testsets  # needs the data of scipy-collections

    found = testsets.problems(os.environ.get("SETS", ",".join(testsets.SETS)).split(","), only_ok="ANY" not in os.environ)
    return [p for p in found if p.fbest is not None]


def job_collections(i, seed, scaled=False):
    """Published problems. Residuals get a realistic size, as if the fit were good or good to 0.1 %.

    Other functions have no natural size. Scaled: the published start is 1000 above the minimum,
    like a bad start of a fit, so that the absolute stopping rule of MINUIT makes sense."""
    p = collection_problems()[i]
    n = len(p.x0)
    x0 = np.array(p.x0, float)
    if seed:
        x0 = x0 + 0.2 * np.where(x0 != 0, np.abs(x0), 1) * np.random.default_rng([seed, n, 6]).uniform(-1, 1, n)
        if p.lo is not None:
            x0 = np.clip(x0, p.lo, p.hi)
    w = 1.0
    if p.r:
        dof = max(len(p.r(p.x0)) - n, 1)
        w = 1 / max(p.fbest / dof, 1e-6 * p.f(p.x0) / dof, 1e-300)
    elif scaled:
        w = 1000 / max(p.f(p.x0) - p.fbest, 1e-300)
    kind = "least squares" if p.r else "general"
    lim = finite(p.lo, p.hi)
    for mode in ("numerical", "analytical"):
        if mode == "analytical" and p.g is None:
            continue
        fit = corpus_type()(lambda x: w * p.f(x), x0, lo=p.lo, hi=p.hi, ref=w * p.fbest, xref=p.xbest)
        if p.r:
            fit.r, fit.j = lambda x: w**0.5 * p.r(x), p.j and (lambda x: w**0.5 * p.j(x))
        elif not scaled:
            fit.goal = max(1e-5 * (p.f(x0) - p.fbest), 1e-12 * max(1, abs(p.fbest)))
        if mode == "analytical":
            fit.g, fit.h = lambda x: w * p.g(x), p.h and (lambda x: w * p.h(x))
        elif p.xbest is not None and p.h and not (lim and np.any((p.xbest <= p.lo) | (p.xbest >= p.hi))):
            h = p.h(p.xbest)
            if np.all(np.isfinite(h)) and np.linalg.eigvalsh(h)[0] > 1e-12 * np.linalg.eigvalsh(h)[-1]:
                fit.err = np.sqrt(np.diag(np.linalg.inv(w * h / 2)))
        names = NUMERICAL if mode == "numerical" else ANALYTICAL
        for s in names:
            if can(s, fit) and not (s.endswith(":h") and fit.h is None) and not (s == "lm" and len(p.r(x0)) < n) and not (s in LSQ and mode == "analytical" and p.j is None):
                yield {"problem": p.name, "source": p.source, "kind": kind, "scaled": scaled, "limits": lim, "seed": seed, "mode": mode} | solve(s, fit)


def job_size(family, n, seed, kind):
    for mode in ("numerical", "analytical"):
        f = family_fit(family, n, seed, kind)
        names = ANALYTICAL
        if mode == "numerical":
            f, names = numerical(f), NUMERICAL
        for s in names:
            if can(s, f):
                yield {"problem": family, "seed": seed, "start": kind, "mode": mode} | solve(s, f)


def job_limits(family, n, seed, where):
    f = family_fit(family, n, seed, "near")
    n = len(f.x0)
    rng = np.random.default_rng([seed, n, 9])
    wide = 30 * f.err
    lo, hi = f.xref - wide * rng.uniform(0.5, 1, n), f.xref + wide * rng.uniform(0.5, 1, n)
    some = rng.permutation(n)[: max(1, n // 5)]
    if where == "minimum at limit":
        hi[some] = f.xref[some] - 1.5 * f.err[some]
    f.lo, f.hi = lo, hi
    f.x0 = np.clip(f.x0, lo + 1e-3 * (hi - lo), hi - 1e-3 * (hi - lo))
    if where == "start near limit":
        f.x0[some] = lo[some] + 1e-3 * (hi - lo)[some]
    if where == "start on limit":
        f.x0[some] = lo[some]
    if where == "minimum at limit":
        f.err = None
        reference(f, f.xref)
        f.err = None
    f = numerical(f)
    for s in NUMERICAL + ["M1:" + w for w in WRAPPED]:
        if can(s, f):
            yield {"problem": family, "seed": seed, "where": where} | solve(s, f)


def job_scale(family, n, seed, decades):
    f = family_fit(family, n, seed, "near")
    n = len(f.x0)
    s = 10 ** (decades * (np.random.default_rng([seed, n, 4]).permutation(n) / (n - 1) - 0.5))
    f = numerical(rescale(f, s))
    for name in NUMERICAL:
        for variant in ("", "x0"):
            if can(name, f):
                yield {"problem": family, "seed": seed, "decades": decades} | solve(name, f, variant=variant)


def job_box(seed, decades):
    """Strictly convex quadratic function in a box. The minimum is known from an active-set method."""
    rng = np.random.default_rng(seed)
    n = int(rng.integers(2, 12))
    q = np.linalg.qr(rng.standard_normal((n, n)))[0]
    a = q * np.logspace(0, decades, n) @ q.T
    c = 3 * rng.standard_normal(n)
    lo = rng.uniform(-2, 0.5, n)
    hi = lo + rng.uniform(0.01, 3, n)
    x0 = np.clip(rng.uniform(-2, 2, n), lo, hi)
    u = np.linalg.cholesky(a).T
    x = lsq_linear(u, u @ c, (lo, hi), method="bvls", tol=1e-14).x
    j = u / 2**0.5
    for mode in ("numerical", "analytical"):
        f = corpus_type()(lambda p: float(0.5 * (p - c) @ a @ (p - c)), x0, r=lambda p: j @ (p - c), j=lambda p: j.copy(), lo=lo, hi=hi, xref=x)
        f.ref = f.f(x)
        if mode == "analytical":
            f.g, f.h = lambda p: a @ (p - c), lambda p: a
        names = NUMERICAL + ["M1:" + s for s in WRAPPED] if mode == "numerical" else ANALYTICAL
        for s in names:
            if can(s, f):
                yield {"problem": "box", "seed": seed, "decades": decades, "mode": mode} | solve(s, f)


def job_noise(family, n, seed, kind, noise):
    f = numerical(family_fit(family, n, seed, kind))
    for name in NUMERICAL:
        for variant in ("", "eps", "step") if noise else ("",):
            if variant and name in (*DERIVATIVE_FREE, "simplex") or variant == "step" and name in (*MINUIT, "lmfit"):
                continue
            if can(name, f):
                yield {"problem": family, "seed": seed, "start": kind, "noise": noise} | solve(name, f, noise=noise, variant=variant)


def job_typical(kind, size, seed, limits):
    fit = typical.make(kind, size, seed, limits)
    for s in NUMERICAL + ["M1:" + w for w in WRAPPED]:
        if can(s, fit) and (r := min((solve(s, fit) for _ in range(3 if size < 10000 else 1)), key=lambda r: r["ms"])):
            yield {"problem": f"{kind} {size}", "seed": seed, "limits": limits} | r


def job_overhead(n, _):
    """Time spent in the solver for each call, for a function that costs almost nothing."""
    f = numerical(family_fit("valley", n, 0, "far"))
    for s in (s for s in NUMERICAL if can(s, f)):
        r = min((solve(s, f) for _ in range(5)), key=lambda r: r["ms"])
        yield {"problem": "overhead", "us": 1e3 * (r["ms"] - r["model_ms"]) / r["calls"]} | r


def jobs(part):
    fits = [f for f in FAMILIES if f != "valley"]
    if part == "corpus":
        return [(job_corpus, i) for i in range(len(corpus_fits()))]
    if part == "size":
        return [
            (job_size, f, n, seed, k)
            for n in (100, 50, 20, 10, 5, 2) for f in FAMILIES for seed in range(4) for k in ("near", "far")
            if not (f == "peaks" and n == 2)
        ]  # fmt: skip
    if part == "limits":
        where = "minimum inside", "minimum at limit", "start near limit", "start on limit"
        return [(job_limits, f, n, seed, w) for n in (20, 10, 5) for f in fits for seed in range(4) for w in where]
    if part == "box":
        return [(job_box, seed, d) for seed in range(400) for d in (1, 3, 5)]
    if part == "scale":
        return [(job_scale, f, n, seed, d) for n in (10, 5) for f in fits for seed in range(5) for d in (0, 2, 4, 6)]
    if part == "noise":
        return [(job_noise, f, n, seed, k, e) for n in (10, 5) for f in fits for seed in range(4) for k in ("near", "far") for e in (0, 1e-10, 1e-6)]
    if part == "collections":
        return [(job_collections, i, seed) for i in range(len(collection_problems())) for seed in range(2)]
    if part == "general":
        return [(job_collections, i, seed, True) for i, p in enumerate(collection_problems()) if p.r is None for seed in range(2)]
    if part == "typical":
        return [(job_typical, *c, seed, lim) for seed in range(10) for c in typical.CASES[::-1] for lim in (False, True)]
    if part == "overhead":
        return [(job_overhead, n, k) for n in (2, 10, 50) for k in range(1)]
    raise KeyError(part)


def key_of(job):
    """A name for a job that does not depend on the list it is in."""
    f, *args = job
    if f is job_corpus:
        p, limits, k, *_ = corpus_fits()[args[0]]
        args = [p.name, limits, k]
    if f is job_collections:
        args = [collection_problems()[args[0]].name, *args[1:]]
    return "/".join(map(str, [f.__name__.removeprefix("job_"), *args]))


def read_done(path):
    """Jobs, and for each one the (solver, setting, with gradient) that are complete. Broken lines are dropped and reported."""
    done, good, broken = defaultdict(set), [], 0
    with open(path) as lines:
        for line in lines:
            try:
                r = json.loads(line)
                done[r["key"]].add((r["solver"], r["setting"], r["gradient"]))
                good.append(line if line.endswith("\n") else line + "\n")
            except (ValueError, KeyError):
                broken += 1
    if broken:
        print(f"{path}: dropped {broken} broken lines", file=sys.stderr)
        new = path.with_suffix(".new")
        new.write_text("".join(good))
        new.replace(path)
    return done


def work(job):
    solvers.ONLY = os.environ.get("SOLVERS")
    warnings.simplefilter("ignore")
    np.seterr(all="ignore")
    key, done, (f, *args) = job
    solvers.DONE = done  # an interrupted run repeats only what is missing
    return "".join(json.dumps({"key": key} | r) + "\n" for r in f(*args) if "skip" not in r)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("part")
    p.add_argument("out")
    p.add_argument("--procs", type=int, default=8)
    p.add_argument("--every", type=int, default=1, help="run only each k-th job, for a test")
    p.add_argument("--solvers", help="comma-separated names, default: all")
    a = p.parse_args()
    if a.part in ("typical", "overhead"):
        os.environ["CLOCK"] = "cpu"  # other programs on the machine do not change the result
    if a.part in ("collections", "general"):
        os.environ.setdefault("FIT_SECONDS", "10")
    if a.solvers:
        os.environ["SOLVERS"] = a.solvers
    path = Path(a.out)
    done = read_done(path) if path.exists() else {}
    keyed = [(key_of(job), job) for job in jobs(a.part)[:: a.every]]
    todo = [(k, done.get(k, set()), job) for k, job in keyed]
    versions = {m.__name__: m.__version__ for m in (np, scipy, lmfit, iminuit)}
    info = {"python": platform.python_version(), "machine": platform.machine(), "system": platform.system(), "scipy_commit": scipy.version.git_revision, **versions}
    path.with_suffix(".info.json").write_text(json.dumps(info | {"arguments": vars(a)}, indent=1))
    with open(path, "a") as out, get_context("spawn").Pool(a.procs, maxtasksperchild=100) as pool:
        for text in pool.imap_unordered(work, todo, chunksize=1):
            out.write(text)
            out.flush()
