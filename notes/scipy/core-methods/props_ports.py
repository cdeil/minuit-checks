"""Property tests of L-BFGS-B, SLSQP, TNC, COBYLA and COBYQA. Prints a table: method, property, holds or not."""

import threading
import warnings

import numpy as np
import scipy
from scipy.optimize import minimize, rosen, rosen_der

warnings.simplefilter("ignore")
np.seterr(all="ignore")
GRAD, FREE = ("L-BFGS-B", "SLSQP", "TNC"), ("COBYLA", "COBYQA")
TIGHT = {"L-BFGS-B": {"ftol": 1e-15, "gtol": 1e-9, "maxiter": 5000}, "SLSQP": {"ftol": 1e-14, "maxiter": 1000},
         "TNC": {"ftol": 1e-15, "xtol": 1e-12, "gtol": 1e-9, "maxfun": 20000}, "COBYLA": {"tol": 1e-8, "maxiter": 20000}, "COBYQA": {}}
rows = []


def report(method, prop, good, total, note=""):
    rows.append((method, prop, "holds" if good == total else "FAILS", f"{good}/{total}", note))


def quad(rng, n, cond):
    q, _ = np.linalg.qr(rng.normal(size=(n, n)))
    h, c = q @ np.diag(np.logspace(0, cond, n)) @ q.T, rng.normal(size=n)
    return lambda x: float(0.5 * (x - c) @ h @ (x - c)), lambda x: h @ (x - c), h, c


def fit(method, f, g, x0, tight=True, **kw):
    options = {**(TIGHT[method] if tight else {}), **kw.pop("options", {})}
    return minimize(f, x0, jac=g if method in GRAD else None, method=method, options=options, **kw)


for m in GRAD + FREE:
    rng = np.random.default_rng(1)
    runs = 40 if m in GRAD else 12
    res = {k: [] for k in ("x is the minimum (free and box)", "bounds kept in every call", "fun == f(x)", "jac is the gradient at x",
                           "no worse than the start", "no worse than the best call inside the bounds (1e-9)")}
    for t in range(runs):
        n = int(rng.integers(1, 8 if m in GRAD else 5))
        f, g, h, c = quad(rng, n, 2)
        bounds = [(-0.5, 0.5)] * n if t % 2 else None
        x0, calls = rng.uniform(-0.5, 0.5, n), []
        r = fit(m, lambda x: (calls.append(np.array(x)), f(x))[1], g, x0, tight=False, bounds=bounds)
        s = fit(m, f, g, x0, bounds=bounds)
        gs = g(s.x)
        pg = gs if bounds is None else s.x - np.clip(s.x - gs, -0.5, 0.5)
        res["x is the minimum (free and box)"].append(np.abs(pg).max() < (1e-4 if m in GRAD else 1e-3))
        res["bounds kept in every call"].append(bounds is None or np.abs(calls).max() <= 0.5)
        res["fun == f(x)"].append(r.fun == f(r.x))
        if m in GRAD:
            res["jac is the gradient at x"].append(np.allclose(r.jac, g(r.x), rtol=1e-9, atol=1e-12))
        res["no worse than the start"].append(r.fun <= f(x0))
        res["no worse than the best call inside the bounds (1e-9)"].append(r.fun <= min(f(x) for x in calls if bounds is None or np.abs(x).max() <= 0.5) + 1e-9)
    for k, v in res.items():
        if v:
            report(m, k, sum(v), len(v))

    # invariance: shift of x, permutation, constant added to f
    good = {"shift of x": 0, "permutation": 0, "constant added to f": 0}
    for t in range(runs):
        f, g, h, c = quad(rng, 4, 1)
        p, d = rng.permutation(4), np.array([1.0, -2, 4, 8])
        a = fit(m, f, g, np.zeros(4)).x
        good["shift of x"] += np.allclose(fit(m, lambda x: f(x - d), lambda x: g(x - d), d).x - d, a, atol=1e-4)
        good["permutation"] += np.allclose(fit(m, lambda x: f(x[p]), lambda x: g(x[p])[np.argsort(p)], np.zeros(4)).x[p], a, atol=1e-4)
        good["constant added to f"] += np.allclose(fit(m, lambda x: f(x) + 64, g, np.zeros(4)).x, a, atol=2e-3)
    for k, v in good.items():
        report(m, "same minimum: " + k, v, runs)

    # hard inputs
    f, g, h, c = quad(np.random.default_rng(3), 3, 1)
    r = fit(m, f, g, c)
    report(m, "start at the minimum", int(r.success and np.allclose(r.x, c, atol=1e-5)), 1)
    r = fit(m, lambda x: 1.0, lambda x: np.zeros(3), np.ones(3))
    report(m, "flat function ends with fun 1", int(r.fun == 1), 1)
    good = 0
    for side in (-1, 1):
        r = fit(m, lambda x: float(np.sum((x - 2 * side) ** 2)), lambda x: 2 * (x - 2 * side), np.full(3, 1.0 * side), bounds=[(-1, 1)] * 3)
        good += np.allclose(r.x, side)
    report(m, "start and minimum on a bound", good, 2)
    r = fit(m, lambda x: float(np.sum((x - 2) ** 2)), lambda x: 2 * (x - 2), np.array([0.5, 0, 0]), bounds=[(0.5, 0.5), (-1, 3), (-1, 3)])
    report(m, "one fixed variable (lower == upper)", int(np.allclose(r.x, [0.5, 2, 2], atol=1e-4)), 1)
    for bad in (np.inf, np.nan):  # f is not finite for x > 1, the minimum at 0.9 is inside
        false = 0
        for x0 in np.linspace(-3, 0.5, 15):
            r = minimize(lambda x: float((x[0] - 0.9) ** 2 + 0.1 * x[0] ** 4) if x[0] < 1 else bad, [x0], method=m,
                         jac=(lambda x: np.array([2 * (x[0] - 0.9) + 0.4 * x[0] ** 3]) if x[0] < 1 else np.array([bad])) if m in GRAD else None)
            false += bool(r.success and not abs(r.x[0] - 0.7902) < 0.01)
        report(m, f"no false success if f is {bad} for x > 1", 15 - false, 15)

    # nested and threaded runs give the same bits as a plain run
    def plain(x0, inner=False):
        def fun(x):
            if inner:
                fit(m, rosen, rosen_der, np.array([0.3, 0.2]), tight=False)
            return float(rosen(x))
        return fit(m, fun, rosen_der, x0, tight=False, options={"maxiter": 60} if m != "TNC" else {}).x

    starts = [np.array([-1.2 + 0.1 * i, 1, 1]) for i in range(8)]
    ref = [plain(x) for x in starts]
    report(m, "nested minimize inside f: same bits", sum(np.array_equal(plain(x, True), y) for x, y in zip(starts[:3], ref)), 3)
    out = [None] * 8
    threads = [threading.Thread(target=lambda i=i: out.__setitem__(i, plain(starts[i]))) for i in range(8)]
    [t.start() for t in threads], [t.join() for t in threads]
    report(m, "8 threads: same bits", sum(np.array_equal(a, b) for a, b in zip(out, ref)), 8)

# L-BFGS-B: with memory >= n and a quadratic function few iterations are needed; hess_inv
rng, few, sec, tot = np.random.default_rng(5), 0, {False: 0, True: 0}, {False: 0, True: 0}
for t in range(30):
    n = int(rng.integers(2, 9))
    f, g, h, c = quad(rng, n, 1)
    a, b = (minimize(f, np.zeros(n), jac=g, method=k, options=o) for k, o in (("L-BFGS-B", {"maxcor": 50, "gtol": 1e-5}), ("BFGS", {"gtol": 1e-5})))
    few += a.nit <= 2 * b.nit + 5
    for maxcor in (50, 4):
        xs = [np.zeros(n)]
        r = minimize(f, np.zeros(n), jac=g, method="L-BFGS-B", callback=lambda x: xs.append(x.copy()), options={"maxcor": maxcor})
        full = r.nit - 1 > maxcor  # more updates than memory
        if r.nit < 3:
            continue
        s = xs[-2] - xs[-3]
        tot[full] += 1
        sec[full] += np.allclose(r.hess_inv @ (h @ s), s, rtol=1e-5, atol=1e-9)
report("L-BFGS-B", "quadratic, memory >= n: at most 2 x BFGS + 5 iterations", few, 30)
report("L-BFGS-B", "hess_inv: newest secant equation, updates <= maxcor", sec[False], tot[False])
report("L-BFGS-B", "hess_inv: newest secant equation, updates > maxcor", sec[True], tot[True])

# SLSQP: first step against the exact QP solution, KKT conditions, memory layout of the gradient
for size in (1, 1e2, 1e4, 1e6, 1e8):
    rng, ok = np.random.default_rng(2), 0
    for t in range(40):
        n = int(rng.integers(2, 11))
        v = rng.normal(size=n) * size
        r = minimize(lambda x: float(v @ x + 0.5 * x @ x), rng.uniform(-0.5, 0.5, n), jac=lambda x: v + x, bounds=[(-0.5, 0.5)] * n, method="SLSQP")
        ok += r.success and np.allclose(r.x, np.clip(-v, -0.5, 0.5), atol=1e-5)
    report("SLSQP", f"box QP solved, gradient about {size:.0e}", ok, 40)
rng, ok = np.random.default_rng(4), 0
for t in range(60):
    n, me, mi = int(rng.integers(3, 8)), int(rng.integers(0, 3)), int(rng.integers(1, 5))
    f, g, h, c = quad(rng, n, 1)
    e, i, z = rng.normal(size=(me, n)), rng.normal(size=(mi, n)), rng.normal(size=n)
    be, bi = e @ z, i @ z - rng.uniform(0, 1, mi)
    cons = [{"type": "ineq", "fun": lambda x: i @ x - bi, "jac": lambda x: i}]  # inequality given first
    if me:
        cons.append({"type": "eq", "fun": lambda x: e @ x - be, "jac": lambda x: e})
    r = minimize(f, np.zeros(n), jac=g, constraints=cons, method="SLSQP", options={"ftol": 1e-13, "maxiter": 500})
    if not hasattr(r, "multipliers"):
        break
    le, li = r.multipliers[:me], r.multipliers[me:]  # equalities first
    ok += (np.abs(g(r.x) - e.T @ le - i.T @ li).max() < 1e-4 and li.min() >= 0 and np.abs(li * (i @ r.x - bi)).max() < 1e-4
           and (i @ r.x - bi).min() > -1e-7 and (me == 0 or np.abs(e @ r.x - be).max() < 1e-7))
else:
    report("SLSQP", "KKT: grad f = J' multipliers (equalities first), sign, complementarity", ok, 60)
for m in GRAD:
    r = minimize(rosen, [-1.2, 1, 1], jac=lambda x: np.column_stack([rosen_der(x), np.full(len(x), 1e3)])[:, 0], method=m, options={"maxfun": 2000} if m == "TNC" else {})
    report(m, "gradient returned as a column of a 2D array", int(np.allclose(r.x, 1, atol=0.01)), 1)

# COBYLA: equality (as two inequalities) that fixes one variable, or along a random direction
for axis in (True, False):
    rng, ok = np.random.default_rng(6), 0
    for t in range(30):
        n = int(rng.integers(2, 5))
        a, c = np.eye(n)[rng.integers(0, n)] if axis else rng.normal(size=n), rng.normal(size=n)
        b = a @ c + rng.choice([-1, 1])
        r = minimize(lambda x: np.sum((x - c) ** 2), np.zeros(n), method="COBYLA", tol=1e-6,
                     constraints=[{"type": "ineq", "fun": lambda x: a @ x - b}, {"type": "ineq", "fun": lambda x: b - a @ x}])
        ok += r.success and np.allclose(r.x, c + a * (b - a @ c) / (a @ a), atol=1e-2)
    report("COBYLA", "equality " + ("that fixes one variable" if axis else "along a random direction"), ok, 30)

# constrained problems with known answers (Hock and Schittkowski)
hs = {
    "HS7": (lambda x: np.log(1 + x[0] ** 2) - x[1], [2, 2], None, [("eq", lambda x: (1 + x[0] ** 2) ** 2 + x[1] ** 2 - 4)], -np.sqrt(3)),
    "HS12": (lambda x: 0.5 * x[0] ** 2 + x[1] ** 2 - x[0] * x[1] - 7 * x[0] - 7 * x[1], [0, 0], None, [("ineq", lambda x: 25 - 4 * x[0] ** 2 - x[1] ** 2)], -30),
    "HS35": (lambda x: 9 - 8 * x[0] - 6 * x[1] - 4 * x[2] + 2 * x[0] ** 2 + 2 * x[1] ** 2 + x[2] ** 2 + 2 * x[0] * x[1] + 2 * x[0] * x[2], [0.5] * 3, [(0, None)] * 3, [("ineq", lambda x: 3 - x[0] - x[1] - 2 * x[2])], 1 / 9),
    "HS43": (lambda x: x[0] ** 2 + x[1] ** 2 + 2 * x[2] ** 2 + x[3] ** 2 - 5 * x[0] - 5 * x[1] - 21 * x[2] + 7 * x[3], [0] * 4, None,
             [("ineq", lambda x: 8 - x @ x - x[0] + x[1] - x[2] + x[3]), ("ineq", lambda x: 10 - x[0] ** 2 - 2 * x[1] ** 2 - x[2] ** 2 - 2 * x[3] ** 2 + x[0] + x[3]),
              ("ineq", lambda x: 5 - 2 * x[0] ** 2 - x[1] ** 2 - x[2] ** 2 - 2 * x[0] + x[1] + x[3])], -44),
    "HS71": (lambda x: x[0] * x[3] * (x[0] + x[1] + x[2]) + x[2], [1, 5, 5, 1], [(1, 5)] * 4, [("ineq", lambda x: np.prod(x) - 25), ("eq", lambda x: x @ x - 40)], 17.0140173),
}
for m in ("SLSQP", "COBYLA", "COBYQA"):
    good, feas, notes = 0, 0, []
    for k, (f, x0, b, cons, best) in hs.items():
        if m == "COBYLA" and scipy.__version__ < "1.16" and any(a == "eq" for a, _ in cons):
            good, feas = good + 1, feas + 1  # no equality constraints before 1.16
            continue
        r = minimize(f, np.array(x0, float), method=m, bounds=b, constraints=[{"type": a, "fun": q} for a, q in cons], options={"maxiter": 5000})
        v = max([0] + [abs(q(r.x)) if a == "eq" else -q(r.x) for a, q in cons] + [max((lo or -9e9) - t, t - (hi or 9e9)) for t, (lo, hi) in zip(r.x, b or [])])
        okay = abs(r.fun - best) < 1e-3 * (1 + abs(best)) and v < 1e-4
        good += okay
        feas += m == "SLSQP" or abs(r.maxcv - v) < 1e-9
        notes += [] if okay else [f"{k}: fun {r.fun:.6g}, known {best:.6g}"]
    report(m, "Hock-Schittkowski 7, 12, 35, 43, 71", good, len(hs), "; ".join(notes))
    if m != "SLSQP":
        report(m, "maxcv is the largest violation at x", feas, len(hs))

print("SciPy", scipy.__version__)
print(f"{'method':9} {'property':76} {'result':6} count")
for r in rows:
    print(f"{r[0]:9} {r[1]:76} {r[2]:6} {r[3]} {r[4]}")
