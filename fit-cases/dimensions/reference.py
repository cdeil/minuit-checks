"""Independent minimum, covariance and profile endpoints. No MINUIT code is used.

L-BFGS-B from several starts finds the basin. Newton steps with an active set and
the analytic gradient polish it. Run this file to rewrite reference.json.
"""

import json
from pathlib import Path

import numpy as np
from scipy.optimize import brentq, minimize

from cases import suite

STORE = Path(__file__).with_name("reference.json")


def bounds(case):
    lo = np.array([-np.inf if a is None else a for a, _ in case.limits], float)
    hi = np.array([np.inf if b is None else b for _, b in case.limits], float)
    return lo, hi


def hessian(case, x, free, scale):
    """Central differences of the analytic gradient in the free coordinates."""
    lo, hi = bounds(case)
    h = np.empty((len(free), len(free)))
    for k, i in enumerate(free):
        d = min(1e-5 * scale[i], 0.3 * (x[i] - lo[i]), 0.3 * (hi[i] - x[i]))
        e = np.zeros(len(x))
        e[i] = d
        h[k] = (case.grad(x + e) - case.grad(x - e))[free] / (2 * d)
    return (h + h.T) / 2


def scales(case, x):
    """Distance over which the objective changes by about one error definition."""
    lo, hi = bounds(case)
    out = np.empty(len(x))
    for i in range(len(x)):
        s = 1e3
        room = max(hi[i] - x[i], x[i] - lo[i])
        side = 1 if hi[i] - x[i] >= x[i] - lo[i] else -1
        s = min(s, room)
        base = case.exact(x)
        for _ in range(60):
            e = np.zeros(len(x))
            e[i] = side * s
            if case.exact(x + e) - base < case.up:
                break
            s /= 3
        out[i] = s
    return out


def polish(case, x, held, scale):
    lo, hi = bounds(case)
    f = case.exact(x)
    for _ in range(200):
        g = case.grad(x)
        near = 1e-9 * scale
        stuck = ((x - lo <= near) & (g > 0)) | ((hi - x <= near) & (g < 0))
        x = np.where(stuck & (x - lo <= near), lo, np.where(stuck, hi, x))
        free = [i for i in range(len(x)) if not stuck[i] and i not in held]
        if not free:
            break
        h = hessian(case, x, free, scale)
        s = scale[free]
        if not np.all(np.isfinite(h)):
            break
        w, v = np.linalg.eigh(h * np.outer(s, s))
        w = np.maximum(np.abs(w), 1e-14 * np.abs(w).max() + 1e-300)
        step = np.zeros(len(x))
        step[free] = -s * (v @ ((v.T @ (g[free] * s)) / w))
        t = 1.0
        for _ in range(60):
            y = np.clip(x + t * step, lo, hi)
            fy = case.exact(y)
            if fy <= f + 1e-13 * abs(f):
                break
            t /= 2
        else:
            break
        done = np.max(np.abs(y - x) / scale) < 1e-10
        x, f = y, fy
        if done:
            break
    return x, case.exact(x)


def descend(case, x0, held=(), scale=None):
    """A local minimum with the coordinates in `held` kept at their start."""
    lo, hi = bounds(case)
    x0 = np.asarray(x0, float)
    scale = np.ones(len(x0)) if scale is None else scale
    lo, hi = lo.copy(), hi.copy()
    for i in held:
        lo[i] = hi[i] = x0[i]

    def fun(z):
        x = np.clip(z * scale, lo, hi)
        v = case.exact(x)
        if not np.isfinite(v):
            return 1e30, np.zeros(len(z))
        return v, case.grad(x) * scale

    r = minimize(
        fun,
        x0 / scale,
        jac=True,
        method="L-BFGS-B",
        bounds=list(zip(lo / scale, hi / scale)),
        options={"maxiter": 5000, "maxfun": 20000, "ftol": 1e-15, "gtol": 1e-10},
    )
    x = np.clip(r.x * scale, lo, hi)
    return polish(case, x, set(held), scale)


def minimum(case):
    if case.solution is not None:
        x = np.array(case.solution, float)
        return x, case.exact(x)
    r = np.random.default_rng(7)
    lo, hi = bounds(case)
    begin = [np.array(case.start)] + [np.array(h, float) for h in case.hints]
    begin += [
        np.clip(b + r.normal(0, 1, case.n) * np.maximum(np.abs(b), 0.3), lo + 1e-3, hi)
        for b in begin
        for _ in range(8)
    ]
    best = None
    for b in begin:
        if not np.isfinite(case.exact(b)):
            continue
        s = np.maximum(np.minimum(scales(case, b), 1e3), 1e-12)
        x, f = descend(case, b, scale=s)
        x, f = polish(case, x, set(), scales(case, x))
        if best is None or f < best[1]:
            best = x, f
    return best


class Profile:
    """Objective minimized over all but the held coordinates, relative to the minimum."""

    def __init__(self, case, ref):
        self.case = case
        self.x = np.array(ref["x"])
        self.f = ref["fval"]
        self.scale = np.array(ref["scale"])
        self.rng = np.random.default_rng(3)
        self.warm = self.x

    def __call__(self, held):
        """`held` maps an index to its value."""
        best = None
        lo, hi = bounds(self.case)
        jitter = self.rng.normal(0, 0.5, (2, len(self.x))) * self.scale
        for x0 in (self.warm, self.x, self.x + jitter[0], self.x + jitter[1]):
            x0 = np.clip(x0, lo, hi)
            for i, v in held.items():
                x0[i] = v
            if not np.isfinite(self.case.exact(x0)):
                continue
            x, f = descend(self.case, x0, tuple(held), self.scale)
            if best is None or f < best[1]:
                best = x, f
        if best is None:
            return 1e6
        self.warm = best[0]
        return (best[1] - self.f) / self.case.up

    def endpoint(self, i, sign, rise=1.0):
        """Absolute endpoint and whether it is a limit."""
        limit = bounds(self.case)[sign > 0][i]
        self.warm = self.x
        a, step = self.x[i], self.scale[i]
        if a == limit:
            return a, True
        for _ in range(80):
            b = a + sign * step
            if sign * (b - limit) >= 0:
                b = limit
            inside = self({i: b}) < rise
            if not inside:
                break
            if b == limit:
                return b, True
            a, step = b, step * 1.3
        else:
            return None, False
        fun = lambda v: self({i: v}) - rise if v != self.x[i] else -rise
        return brentq(fun, a, b, xtol=1e-7 * self.scale[i], rtol=1e-14), False


CONTOUR = 2.2788685663767296  # -2 log(1 - 0.68)


def reference(case):
    if case.kind == "none":
        return {"x": None, "fval": 0.0}
    x, f = minimum(case)
    s = scales(case, x)
    out = {"x": x.tolist(), "fval": float(f), "scale": s.tolist()}
    lo, hi = bounds(case)
    free = [i for i in range(case.n) if lo[i] < x[i] < hi[i]]
    out["free"] = free
    if case.kind == "regular":
        h = hessian(case, x, free, s)
        t = s[free]
        cov = 2 * case.up * np.linalg.inv(h * np.outer(t, t)) * np.outer(t, t)
        out["sigma"] = np.sqrt(np.diag(cov)).tolist()
        c = cov / np.outer(out["sigma"], out["sigma"])
        out["corr01"] = float(c[0, 1]) if free[:2] == [0, 1] else None
        full = s.copy()
        full[free] = out["sigma"]
        out["scale"] = full.tolist()
    p = Profile(case, out)
    out["minos"] = {
        str(i): [p.endpoint(i, -1), p.endpoint(i, 1)] for i in case.interest
    }
    if 2 <= case.n <= 20:
        out["extent"] = {
            str(i): [p.endpoint(i, -1, CONTOUR), p.endpoint(i, 1, CONTOUR)]
            for i in case.interest
        }
    return out


def load():
    return json.loads(STORE.read_text())


def compute(name):
    return name, reference(next(c for c in suite() if c.name == name))


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    from fnmatch import fnmatch
    from sys import argv

    names = [c.name for c in suite() if fnmatch(c.name, (argv[1:] or ["*"])[0])]
    known = load() if STORE.exists() and argv[1:] else {}
    with ProcessPoolExecutor(6) as pool:
        for name, ref in pool.map(compute, names):
            known[name] = ref
            print(name, ref["fval"], ref.get("minos"), flush=True)
    order = [c.name for c in suite() if c.name in known]
    lines = [f"{json.dumps(k)}: {json.dumps(known[k])}" for k in order]
    STORE.write_text("{\n" + ",\n".join(lines) + "\n}\n")
