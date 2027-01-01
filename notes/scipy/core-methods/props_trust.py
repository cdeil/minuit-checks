"""Property tests of the trust-region minimizers of SciPy and their parts.

Run: uv run --isolated --no-project --with "scipy==1.18.1" python props_trust.py
Prints: method, property, holds/FAILS, detail. Random problems have fixed seeds.
"""
import sys
import warnings

import numpy as np
import scipy
from scipy.optimize import (BFGS, SR1, Bounds, LinearConstraint,
                            NonlinearConstraint, minimize, rosen, rosen_der,
                            rosen_hess)
from scipy.optimize._trlib import get_trlib_quadratic_subproblem
from scipy.optimize._trustregion_constr.projections import projections
from scipy.optimize._trustregion_constr.qp_subproblem import (eqp_kktfact,
                                                              modified_dogleg,
                                                              projected_cg)
from scipy.optimize._trustregion_dogleg import DoglegSubproblem
from scipy.optimize._trustregion_exact import IterativeSubproblem
from scipy.optimize._trustregion_ncg import CGSteihaugSubproblem

warnings.simplefilter("ignore")
norm = np.linalg.norm
UNCON = ["dogleg", "trust-ncg", "trust-exact", "trust-krylov"]
SUB = {
    "dogleg": DoglegSubproblem,
    "trust-ncg": CGSteihaugSubproblem,
    "trust-exact": lambda x, f, g, h, _: IterativeSubproblem(x, f, g, h),
    "trust-krylov": get_trlib_quadratic_subproblem(-2.0, -3.0),
    "trust-krylov inexact=False": get_trlib_quadratic_subproblem(1e-8, 1e-6),
}


def report(method, prop, ok, detail=""):
    print(f"{method:27s}| {prop:52s}| {'holds' if ok else 'FAILS'} | {detail}")


def exact_value(H, g, radius):
    """Minimum of g.p + p.H.p/2 for |p| <= radius, by eigendecomposition."""
    w, V = np.linalg.eigh(H)
    c = V.T @ g
    if w[0] > 0 and norm(c / w) <= radius:
        return -0.5 * np.sum(c * c / w)
    lo = max(0.0, -w[0])
    low = w - w[0] < 1e-13 * max(1, abs(w).max())
    y = np.zeros_like(c)
    y[~low] = -c[~low] / (w[~low] + lo)
    if norm(c[low]) < 1e-12 * max(1, norm(g)) and norm(y) <= radius:  # hard case
        if lo > 0:
            y[0] = np.sqrt(radius**2 - y @ y)
    else:
        a, b = lo, lo + norm(g) / radius + abs(w).max() + 1
        for _ in range(200):
            m = (a + b) / 2
            a, b = (m, b) if norm(c / (w + m)) > radius else (a, m)
        y = -c / (w + b)
    return c @ y + 0.5 * np.sum(w * y * y)


def problem(kind, n, rng):
    Q = np.linalg.qr(rng.normal(size=(n, n)))[0]
    w = rng.uniform(0.1, 10, n)
    c = rng.normal(size=n)
    if kind in ("indefinite", "hard case", "saddle g=0"):
        w[: max(1, n // 2)] *= -1
    if kind == "singular":
        w[0] = 0
    if kind == "hard case":
        c[np.argmin(w)] = 0
    if kind == "saddle g=0":
        c[:] = 0
    H = Q @ np.diag(w) @ Q.T
    return (H + H.T) / 2, Q @ c


def subproblems():
    for kind in ("definite", "indefinite", "singular", "hard case", "saddle g=0"):
        for name, cls in SUB.items():
            if name == "dogleg" and kind != "definite":
                continue
            if kind == "saddle g=0" and name != "trust-exact":
                continue  # the caller stops before, and 0/0 is expected
            rng = np.random.default_rng(0)
            q, r, cauchy, flag, err = [], [], 0, 0, 0
            for _ in range(600):
                n = int(rng.choice([1, 2, 3, 5, 10]))
                n = max(n, 2) if kind == "hard case" else n
                H, g = problem(kind, n, rng)
                D = 10 ** rng.uniform(-2, 2)
                s = cls(np.zeros(n), lambda x: 0.0, lambda x: g, lambda x: H, None)
                try:
                    p, hits = s.solve(D)
                except UnboundLocalError:
                    err += 1
                    continue
                v = g @ p + 0.5 * p @ H @ p
                q.append(v / exact_value(H, g, D))
                r.append(norm(p) / D)
                if norm(g):  # at least 80 % of the decrease at the Cauchy point (N&W 4.20)
                    t, gHg = D / norm(g), g @ H @ g
                    t = min(t, g @ g / gHg) if gHg > 0 else t
                    cauchy += v > 0.8 * (-t * g @ g + 0.5 * t * t * gHg)
                flag += bool(hits) != (r[-1] > 0.9) and bool(hits)
            bad = cauchy + flag + err
            report(name, f"subproblem, {kind}: 80 % of Cauchy decrease", not bad,
                   f"min {min(q):.2g} median {np.median(q):.3g} of the optimum, "
                   f"{cauchy} below Cauchy, {err} exceptions")
            report(name, f"subproblem, {kind}: |p| <= radius", max(r) < 1 + 1e-6,
                   f"max |p|/radius {max(r):.3g}")


def unconstrained():
    rng = np.random.default_rng(1)
    for m in UNCON:
        H, g = problem("definite", 4, rng)
        r = minimize(lambda x: g @ x + 0.5 * x @ H @ x, np.zeros(4), method=m,
                     jac=lambda x: g + H @ x, hess=lambda x: H,
                     options=dict(initial_trust_radius=900, gtol=1e-3))
        report(m, "quadratic: at most 5 Newton steps", r.nit <= 5, f"nit {r.nit}")

        def run(shift=0.0, const=0.0, scale=1.0, flip=False, x0=(-1.2, 1, 0.5)):
            s = slice(None, None, -1) if flip else slice(None)
            fs = []
            res = minimize(lambda x: scale * (rosen((x - shift)[s]) + const),
                           np.array(x0)[s] + shift, method=m,
                           jac=lambda x: scale * rosen_der((x - shift)[s])[s],
                           hess=lambda x: scale * rosen_hess((x - shift)[s])[s, s],
                           options=dict(gtol=1e-6 * scale), callback=lambda intermediate_result:
                           fs.append(intermediate_result.fun))
            return res, fs
        x0 = (1.2, 1.3, 1.6) if m == "dogleg" else (-1.2, 1, 0.5)
        r0, fs = run(x0=x0)
        report(m, "f never increases", bool(np.all(np.diff(fs) <= 0)), f"nit {r0.nit}")
        report(m, "x, fun, jac of the result agree", r0.fun == rosen(r0.x)
               and np.array_equal(r0.jac, rosen_der(r0.x)))
        report(m, "permutation of x", abs(run(flip=True, x0=x0)[0].nit - r0.nit) <= 2,
               f"nit {r0.nit} -> {run(flip=True, x0=x0)[0].nit}")
        report(m, "shift of x by 8", abs(run(8, x0=x0)[0].nit - r0.nit) <= 2,
               f"nit {r0.nit} -> {run(8, x0=x0)[0].nit}")
        report(m, "constant 1 added to f", run(const=1, x0=x0)[0].success,
               f"nit {r0.nit} -> {run(const=1, x0=x0)[0].nit}")
        for s in (1e-4, 1e-8, 1e4):
            r = run(scale=s, x0=x0)[0]
            report(m, f"f and gtol scaled by {s:g}", r.success,
                   f"nit {r0.nit} -> {r.nit}, |x-1| {norm(r.x - 1):.1e}")
        if m != "dogleg":
            f = lambda x: x[0]**2 - x[1]**2 + x[1]**4 / 4
            r = minimize(f, [1, 1e-3], method=m, hess=lambda x: np.diag([2, 3*x[1]**2 - 2]),
                         jac=lambda x: np.array([2*x[0], x[1]**3 - 2*x[1]]))
            report(m, "leaves a saddle", r.success and abs(r.fun + 1) < 1e-6)
            k = lambda x: abs(x - 5) < 1  # Huber loss: linear far from 5
            bad = 0
            for _ in range(100):
                r = minimize(lambda x: np.sum(np.where(k(x), (x-5)**2/2, abs(x-5) - 0.5)),
                             rng.uniform(0, 10, 3), jac=lambda x: np.clip(x - 5, -1, 1),
                             hess=lambda x: np.diag(k(x) * 1.0), method=m)
                bad += not (r.success and r.fun < 1e-6)
            report(m, "Huber loss (singular Hessian far away)", bad == 0, f"{bad} of 100 starts fail")
        for v in (np.nan, np.inf):
            report(m, f"f = {v} outside a region", log_barrier(m, v))


def log_barrier(m, v, **kw):
    try:
        r = minimize(lambda x: x[0] - np.log(x[0]) if x[0] > 0 else v, [3.0],
                     jac=lambda x: 1 - 1 / x, hess=lambda x: np.array([[1 / x[0]**2]]),
                     method=m, **kw)
    except ValueError:
        return False
    return bool(r.success and abs(r.x[0] - 1) < 1e-3)


def constr_parts():
    rng = np.random.default_rng(2)
    e, kkt, dl, off, box, rad = 0, 0, 0, 0, 0, 0
    for _ in range(1000):
        n = int(rng.integers(2, 8))
        m = int(rng.integers(1, n))
        A, x, y = rng.normal(size=(m, n)), rng.normal(size=n), rng.normal(size=m)
        pinv = np.linalg.pinv(A)
        for meth in ("QRFactorization", "SVDFactorization"):
            Z, LS, Y = projections(A, meth)
            e = max(e, norm(Z @ x - (x - pinv @ A @ x)) / norm(x),
                    norm(LS @ x - pinv.T @ x) / norm(pinv.T @ x),
                    norm(Y @ y - pinv @ y) / norm(pinv @ y))
        H = rng.normal(size=(n, n))
        H = H @ H.T + 0.1 * np.eye(n)
        p, _ = projected_cg(H, x, Z, Y, y, tol=1e-25)
        q, _ = eqp_kktfact(scipy.sparse.csc_array(H), x, scipy.sparse.csc_array(A), y)
        kkt = max(kkt, norm(p - q) / norm(q))
        D, lb = 10 ** rng.uniform(-1, 1), -rng.uniform(0.01, 2, n)
        d = modified_dogleg(A, Y, y, D, lb, np.full(n, np.inf))
        dl += norm(d) > D * (1 + 1e-9) or (d < lb - 1e-12).any() or \
            norm(A @ d + y) > norm(y) * (1 + 1e-12)
        d, _ = projected_cg(H, 5 * x, Z, Y, 0 * y, D, lb, np.full(n, np.inf))
        off += norm(A @ d) > 1e-8
        box += (d < lb - 1e-12).any()
        rad += norm(d) > D * (1 + 1e-9)
    t = "trust-constr"
    report(t, "projections agree with the pseudoinverse", e < 1e-9, f"max rel. error {e:.1e}")
    report(t, "projected CG agrees with the KKT solution", kkt < 1e-6, f"max rel. error {kkt:.1e}")
    report(t, "normal step: in radius and box, |Ad+b| not larger", dl == 0, f"{dl} of 1000")
    report(t, "tangential step in radius and box", box + rad == 0)
    report(t, "tangential step keeps A d = 0", off == 0, f"{off} of 1000 violate it")


def constrained():
    t = "trust-constr"
    for kind in ("equality", "inequality", "bounds"):
        for hname in ("exact", "BFGS"):
            rng = np.random.default_rng(3)
            ex, ev, sign, barrier = [], [], 0, 0
            for _ in range(60):
                H, _ = problem("definite", 4, rng)
                xs = rng.normal(size=4)
                A = np.eye(4) if kind == "bounds" else rng.normal(size=(2, 4))
                act = rng.random(len(A)) < 0.5
                mu = rng.uniform(0.1, 3, len(A)) * (act | (kind == "equality"))
                up = A @ xs + np.where(mu > 0, 0, 1.0)
                c = -H @ xs - A.T @ mu
                kw = dict(bounds=Bounds(-np.inf, up)) if kind == "bounds" else dict(
                    constraints=LinearConstraint(A, up if kind == "equality" else -np.inf, up))
                r = minimize(lambda x: 0.5 * x @ H @ x + c @ x, xs + rng.normal(size=4),
                             jac=lambda x: H @ x + c, method=t,
                             hess=(lambda x: H) if hname == "exact" else BFGS(), **kw)
                ex.append(abs(r.x - xs).max())
                ev.append(abs(r.v[0] - mu).max())
                sign += norm(r.grad + A.T @ r.v[0] - r.lagrangian_grad) > 1e-12
                barrier += r.success and r.get("barrier_parameter", 0) > 1e-8
            p = f"{kind}, {hname} Hessian: "
            report(t, p + "|dx| < 1e-5", max(ex) < 1e-5, f"median {np.median(ex):.1e} max {max(ex):.1e}")
            report(t, p + "multipliers < 1e-4", max(ev) < 1e-4, f"median {np.median(ev):.1e} max {max(ev):.1e}")
            report(t, p + "lagrangian_grad = grad + J.T v", sign == 0)
            if kind != "equality":
                report(t, p + "barrier_tol reached", barrier == 0, f"{barrier} of 60 stop too early")
    circle = NonlinearConstraint(lambda x: x @ x - 1, 0, 0, jac=lambda x: 2 * x[None],
                                 hess=lambda x, v: 2 * v[0] * np.eye(2))
    a = np.pi / 12
    r = minimize(lambda x: 2 * (x @ x - 1) - x[0], [np.cos(a), np.sin(a)], method=t,
                 jac=lambda x: 4 * x - [1, 0], hess=lambda x: 4 * np.eye(2), constraints=circle)
    report(t, "Maratos problem (second order correction)", norm(r.x - [1, 0]) < 1e-6
           and abs(r.v[0][0] + 1.5) < 1e-6, f"nit {r.nit} v {r.v[0]}")
    for v in (np.nan, np.inf):
        report(t, f"f = {v} outside a region", log_barrier(t, v))
    for s in (1, 1e3):
        a = s * np.array([1, 0.7, 0.3])
        A = np.array([a, 7.7 * a])
        r = minimize(lambda x: x @ x, [3.0, 0, -1], jac=lambda x: 2 * x, method=t,
                     hess=lambda x: 2 * np.eye(3), constraints=LinearConstraint(A, A @ np.ones(3), A @ np.ones(3)))
        d = norm(r.x - a * a.sum() / (a @ a))
        report(t, f"redundant equality, scale {s:g}", d < 1e-5, f"|dx| {d:.1e} success {r.success}")


def updates():
    for cls, kw in ((BFGS, {}), (BFGS, dict(exception_strategy="damp_update")), (SR1, {})):
        rng = np.random.default_rng(4)
        sec = inv = 0
        pd = True
        for _ in range(200):
            n = int(rng.integers(1, 7))
            Q, _ = problem("definite", n, rng)
            b, h = cls(**kw), cls(**kw)
            b.initialize(n, "hess")
            h.initialize(n, "inv_hess")
            # same start scale for both forms, otherwise they are not inverses
            b.init_scale, h.init_scale = 2.0, 0.5
            for _ in range(8):
                s = rng.normal(size=n)
                B0 = b.get_matrix()
                b.update(s, Q @ s)
                h.update(s, Q @ s)
                damped = kw and (s @ Q @ s < 0.2 * (s @ B0 @ s) or s @ Q @ s < 0)
                if not damped and cls is BFGS and not kw:
                    sec = max(sec, norm(b @ s - Q @ s) / norm(Q @ s), norm(h @ (Q @ s) - s) / norm(s))
                pd &= cls is SR1 or np.linalg.eigvalsh(b.get_matrix())[0] > 0
            if cls is BFGS and not kw:
                inv = max(inv, norm(b.get_matrix() @ h.get_matrix() - np.eye(n)))
            if cls is SR1:  # exact after n steps on a quadratic (N&W theorem 6.1)
                sec = max(sec, norm(b.get_matrix() - Q) / norm(Q))
        name = cls.__name__ + (" damped" if kw else "")
        if not kw:
            report(name, "secant equation" if cls is BFGS else "finds the Hessian of a quadratic",
                   sec < 1e-5, f"max rel. error {sec:.1e}")
        if cls is BFGS:
            report(name, "stays positive definite", bool(pd))
        if cls is BFGS and not kw:
            report(name, "B and H are inverses", inv < 1e-6, f"max error {inv:.1e}")
        b = cls(**kw)
        b.initialize(2, "hess")
        b.init_scale = 1.0
        s = np.array([1.0, 0.5])
        b.update(s, -s)
        M = b.get_matrix()
        if cls is BFGS:
            want = 0.2 * s @ s if kw else s @ s  # damped: s.B.s = 0.2 s.B0.s; skip: B0
            report(name, "negative curvature: as documented", np.isclose(s @ M @ s, want))
        else:
            report(name, "follows negative curvature", np.allclose(M @ s, -s))


if __name__ == "__main__":
    print("SciPy", scipy.__version__, "NumPy", np.__version__, "Python", sys.version.split()[0])
    subproblems()
    unconstrained()
    constr_parts()
    constrained()
    updates()
