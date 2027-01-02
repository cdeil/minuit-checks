"""features.py PART: properties of each fit at the best minimum found by any solver, one line for each fit.

size_i  distance along axis i from the minimum that raises the cost by 1 (limits ignored), infinite if none is found
scaling largest / smallest size (finite ones)
far     largest distance of the start from the minimum, in units of size
cond    condition number of the second derivatives in units of size
active  number of parameters that end at a limit"""
import json, os, signal, sys, time
import numpy as np
import bench, corpus, run as old

def size(f, x, i, f0):
    """Smallest of the two directions."""
    found = []
    for sign in (1, -1):
        h, last = 1e-12 * max(abs(x[i]), 1e-6), 0
        for _ in range(80):
            y = x.copy(); y[i] += sign * h
            v = f(y) - f0
            if not np.isfinite(v): break
            if v >= 1:
                a, b = last, h
                for _ in range(12):
                    m = (a + b) / 2; y[i] = x[i] + sign * m
                    w = f(y) - f0
                    a, b = (a, m) if not w < 1 else (m, b)
                found.append(b); break
            last, h = h, h * 2
            if h > 1e9 * max(abs(x[i]), 1): break
    return min(found) if found else np.inf

def describe(f, x, x0, lo, hi):
    f0 = f(x); n = len(x)
    s = np.array([size(f, x, i, f0) for i in range(n)])
    good = np.isfinite(s)
    out = {"flat_axes": int((~good).sum()), "active": 0}
    if lo is not None:
        span = np.where(np.isfinite(hi - lo), hi - lo, np.maximum(np.abs(x), 1))
        t = np.minimum(1e-5 * span, np.where(good, 1e-2 * s, np.inf))
        out["active"] = int(((x - lo <= t) | (hi - x <= t)).sum())
    if good.any():
        out["scaling"] = float(s[good].max() / s[good].min())
        out["far"] = float((np.abs(x0 - x)[good] / s[good]).max())
        k = np.flatnonzero(good); e = 0.2 * s; m = len(k); h = np.zeros((m, m))
        d = lambda *q: f(x + sum(c * e[j] * np.eye(n)[j] for j, c in q))  # noqa
        for a in range(m):
            h[a, a] = (d((k[a], 1)) + d((k[a], -1)) - 2 * f0) / 0.04
            for b in range(a):
                h[a, b] = h[b, a] = (d((k[a], 1), (k[b], 1)) + d((k[a], -1), (k[b], -1)) - d((k[a], 1), (k[b], -1)) - d((k[a], -1), (k[b], 1))) / 0.16
        if np.all(np.isfinite(h)):
            w = np.linalg.eigvalsh(h)
            out["cond"] = float(w[-1] / w[0]) if w[0] > 0 else float("inf")
    return out

def fits(part):
    if part == "corpus":
        for p, limits, k, label, x0 in bench.corpus_fits():
            r = old.residuals(p, p.model) if p.model else None
            lo, hi = old.bounds(p, limits)
            if p.make:
                c = p.make(old.Counted(p.model) if p.model else None)
                f = lambda x, c=c: float(c(*x))
            else:
                f = lambda x, r=r: float(np.sum(r(x) ** 2))
            yield f"corpus/{p.name}/{limits}/{k}", f, np.array(x0, float), lo, hi, np.array(bench.corpus_refs()[f"{p.name}/{'limits' if limits else 'free'}"]["x"])
        return
    for job in bench.jobs(part):
        i, seed = job[1:3]; p = bench.collection_problems()[i]; n = len(p.x0); x0 = np.array(p.x0, float)
        if seed:
            x0 = x0 + 0.2 * np.where(x0 != 0, np.abs(x0), 1) * np.random.default_rng([seed, n, 6]).uniform(-1, 1, n)
            if p.lo is not None: x0 = np.clip(x0, p.lo, p.hi)
        w = 1.0
        if p.r: dof = max(len(p.r(p.x0)) - n, 1); w = 1 / max(p.fbest / dof, 1e-6 * p.f(p.x0) / dof, 1e-300)
        elif part == "general": w = 1000 / max(p.f(p.x0) - p.fbest, 1e-300)
        yield bench.key_of(job), lambda x, p=p, w=w: w * p.f(x), x0, p.lo, p.hi, None if p.xbest is None else np.array(p.xbest)

class Late(Exception): pass
def late(*_): raise Late
signal.signal(signal.SIGALRM, late)
part = sys.argv[1]; best = {}
for line in open(f"merged/{part}.jsonl"):
    r = json.loads(line)
    if r.get("x") and np.isfinite(r["fval"]) and (r["key"] not in best or r["fval"] < best[r["key"]][0]): best[r["key"]] = r["fval"], r["x"]
np.seterr(all="ignore")
with open(f"results/features-{part}.jsonl", "w") as out:
    for key, f, x0, lo, hi, xref in fits(part):
        x = np.array(best[key][1]) if key in best else xref
        row = {"key": key}
        if x is not None:
            if xref is not None and f(xref) <= f(x): x = xref
            signal.alarm(20)
            try: row |= describe(f, x, x0, lo, hi)
            except Late: row["late"] = True
            signal.alarm(0)
        out.write(json.dumps(row) + "\n")
